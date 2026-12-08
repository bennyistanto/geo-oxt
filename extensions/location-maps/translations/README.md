# Translating Location Maps

Every text the extension shows, in its windows, its menus and on the maps it draws, comes from one Markdown file per
language in this folder. You need no programming and no special tools to translate: a text editor is enough.

| File | Language | Texts |
|---|---|---|
| [en.md](en.md) | English | the source, 208 texts |
| [id.md](id.md) | Bahasa Indonesia | 208 of 208 |

## Which language is shown

The extension uses the language LibreOffice shows its own menus in (Tools > Options > Language Settings > Languages >
User interface). When there is no file for that language, or a text is missing from it, English is used for that text.
`pt-BR` uses `pt-BR.md` if it exists, otherwise `pt.md`.

## Add a language

1. Copy `en.md` to a file named after the language code LibreOffice uses, such as `fr.md`, `es.md` or `pt-BR.md`.
2. Change the two lines at the top: `language:` to the same code as the file name, and `name:` to the name of the
   language in itself, such as `Français`. A file whose `language:` line does not match its name is skipped.
3. Translate the text under each `## ` heading. Leave the headings themselves alone.

The notes at the top of `en.md` explain the format. In short:

- `## key` names a text. Never change or translate it.
- The lines under it are the text. Several lines are joined with spaces; a blank line starts a new paragraph.
- Lines starting with `>` are notes for you. They are not shown, and you need not translate them.
- Words in curly brackets, such as `{n}`, `{name}` or `{km}`, are filled in by the extension. Keep them, spelled
  exactly the same, wherever your sentence needs them. A text that loses or renames one is replaced by English.
- `# ` headings only group the texts. They are not shown.

Some texts need care:

- `hemisphere.n`, `.s`, `.e` and `.w` are the letters after a coordinate, such as LU, LS, BT and BB in Indonesian.
  They are written on the map grid, and people may type them. English N, S, E and W are always understood as well.
- `extension.description` is shown in Tools > Extensions. It names LibreOffice menus, such as Insert > Location Map;
  use the words LibreOffice itself uses in your language.
- Short texts are buttons or list entries. Keep them short, as long texts can be cut off.

## Improve a language

Open the file, change the text under the heading, and keep the heading. The same rules apply.

## Check your file

With Python 3 installed, from the `extensions/location-maps` folder:

```
python tools/build_oxt.py
```

This builds `dist/location-maps-VERSION.oxt` and reports, for every language, how many texts are translated, which
are missing, and which keep other `{names}` than English. Install the new `.oxt` with Tools > Extensions > Add.

To see a translation without installing LibreOffice in that language, set `LOCATIONMAPS_LANGUAGE` before starting
LibreOffice. In PowerShell on Windows:

```powershell
$env:LOCATIONMAPS_LANGUAGE = "id"; & "C:\Program Files\LibreOffice\program\soffice.exe"
```

Close every LibreOffice window first, including the Quickstarter in the taskbar, or the running LibreOffice is used and
the setting is ignored. The menus of LibreOffice itself stay in their language; the setting changes only this extension.

## The guide in your language

[HOWTO.md](../HOWTO.md) is the guide in English and [HOWTO.id.md](../HOWTO.id.md) in Bahasa Indonesia. A translated
guide is welcome too: copy `HOWTO.md` to `HOWTO.xx.md` and use the same words as your translation file, so the guide
names the buttons as the windows show them. With your language in `translations/`, this makes its pictures in
`examples/screenshots/xx/` (Windows only):

```powershell
& "C:\Program Files\LibreOffice\program\python.exe" -X utf8 -B extensions/location-maps/tools/screenshots.py xx
```

The marker note, titles and Writer text in the pictures are set in `TEXT` at the top of `tools/screenshots.py`: add
your language there first.

## Send it

Open a pull request with your file at <https://github.com/bennyistanto/geo-oxt>, or attach the file to a new issue
there. Say which language it is, and whether a native speaker has read it.
