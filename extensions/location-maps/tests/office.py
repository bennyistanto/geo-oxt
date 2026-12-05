"""Starts a private, headless LibreOffice for tests and always ends it.

Creating documents can make LibreOffice contact the default printer, so printer lookup is switched off.
"""
import os
import re
import signal
import subprocess
import sys
import tempfile
import time
import zipfile
from contextlib import contextmanager
from pathlib import Path

import uno
from com.sun.star.beans import PropertyValue


def props(**kw):
    out = []
    for k, v in kw.items():
        p = PropertyValue()
        p.Name, p.Value = k, v
        out.append(p)
    return tuple(out)


def saved_colours(path):
    """(fill style, colour) of each named shape, read from the ODS file itself."""
    xml = zipfile.ZipFile(path).read("content.xml").decode("utf8")
    styles = {}
    for m in re.finditer(r'<style:style style:name="(gr\d+)".*?(?:</style:style>|/>)', xml, re.S):
        fill, colour = re.search(r'draw:fill="(\w+)"', m[0]), re.search(r'draw:fill-color="#(\w+)"', m[0])
        styles[m[1]] = (fill[1].upper() if fill else None, int(colour[1], 16) if colour else None)
    return {re.search(r'draw:name="([^"]*)"', m[1])[1]: styles[re.search(r'draw:style-name="([^"]+)"', m[1])[1]]
            for m in re.finditer(r'<draw:[\w-]+ ([^>]*draw:name="(?:ZM\d|key)[^>]*)>', xml)}


SETTINGS = """<?xml version="1.0" encoding="UTF-8"?>
<oor:items xmlns:oor="http://openoffice.org/2001/registry">
<item oor:path="/org.openoffice.Office.Update/Update"><prop oor:name="Enabled" oor:op="fuse"><value>false</value></prop></item>
</oor:items>
"""


def new_profile(folder):
    """Prepare a profile with updates off. On Windows a test profile with them on can update the installed LibreOffice: it happened."""
    user = Path(folder) / "user"
    user.mkdir(parents=True)
    (user / "registrymodifications.xcu").write_text(SETTINGS, encoding="utf8")
    return f"-env:UserInstallation={Path(folder).as_uri()}"


@contextmanager
def office(oxt=None, desktop=None):
    """oxt: an extension to install into the private profile first. desktop: a HiddenDesktop for real windows, else headless."""
    exe = Path(sys.executable).with_name("soffice.exe" if sys.platform == "win32" else "soffice")
    pipe = f"locationmaps{os.getpid()}"
    # LibreOffice's python.exe sets PYTHONHOME and similar. Remove them, so LibreOffice starts as it does for a user.
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("PYTHON", "UNO_", "URE_"))}
    env.update(SAL_DISABLE_PRINTERLIST="1", SAL_DISABLE_DEFAULTPRINTER="1")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        profile = new_profile(tmp)
        if oxt:
            unopkg = exe.with_name("unopkg.com" if sys.platform == "win32" else "unopkg")
            r = subprocess.run([str(unopkg), "add", "--suppress-license", profile, str(oxt)], env=env, capture_output=True, text=True, timeout=180)
            if r.returncode:
                raise RuntimeError(f"unopkg failed: {r.stdout} {r.stderr}")
        args = [str(exe), profile, "--norestore", "--nologo", f"--accept=pipe,name={pipe};urp;"]
        pid = desktop.start(args, env) if desktop else subprocess.Popen(args + ["--headless"], env=env).pid
        try:
            local = uno.getComponentContext()
            res = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
            for _ in range(60):
                try:
                    ctx = res.resolve(f"uno:pipe,name={pipe};urp;StarOffice.ComponentContext")
                    break
                except Exception:
                    time.sleep(1)
            else:
                raise RuntimeError("LibreOffice did not start")
            yield ctx, ctx.ServiceManager.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
        finally:
            if sys.platform == "win32":
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(pid)], capture_output=True)
            else:
                os.kill(pid, signal.SIGKILL)
