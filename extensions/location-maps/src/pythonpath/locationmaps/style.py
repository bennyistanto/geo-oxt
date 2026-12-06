"""How values become colours: data types, classification methods and palettes. Standard library only.

Colours are from ColorBrewer. This product includes color specifications and designs developed by Cynthia Brewer
(http://colorbrewer.org/). See LICENSE-ColorBrewer.txt.
"""
import json
import math
import re
from bisect import bisect_left, bisect_right
from collections import Counter
from pathlib import Path

from .i18n import t

PALETTES = json.loads((Path(__file__).with_name("palettes.json")).read_text("utf8"))
# The texts of the choices are keys of translations/en.md (see i18n.py)
SYMBOLOGY = {k: f"symbology.{k}" for k in ("single", "unique", "graduated")}
SCHEMES = {k: f"scheme.{k}" for k in ("seq", "div", "qual")}
METHODS = {k: f"method.{k}" for k in ("natural", "quantile", "equal", "manual", "headtail", "geometric", "arithmetic")}
MOST = {"seq": 9, "div": 11, "qual": 12}  # colours in the largest version of a palette
FIRST = {"seq": "Blues", "div": "RdBu", "qual": "Set2"}  # palette when the colour scheme changes
FILLS = {0xC6DBEF: "fill.light_blue", 0x6BAED6: "fill.blue", 0xC7E9C0: "fill.light_green", 0xFDD0A2: "fill.sand", 0xD9D9D9: "fill.grey",
         0xFFFFFF: "fill.white"}
DEFAULT = {"symbology": "graduated", "scheme": "seq", "classes": 5, "method": "quantile", "limits": [], "middle": 0.0, "palette": "Blues",
           "reverse": False, "colour": 0xC6DBEF, "column": None, "column_index": None, "nodata": "hatch", "background": "white",
           "divide": None, "divide_index": None, "per": 1, "labels": "none", "label_size": 6, "label_fit": True,
           "title": "", "scalebar": True, "north": False, "neighbours": True}
PER = (1, 100, 1000, 10000, 100000)  # what a divided value is given per, for example per 100,000 people
LABELS = {k: f"labels.{k}" for k in ("none", "names", "values", "both")}
LABEL_SIZES = (5, 6, 7, 8, 9, 10)  # points
OTHER = 0xD9D9D9
MISSING = {"", "-", "n/a", "na", "#n/a", "no data", "tidak ada data", "t/a"}  # text that means "no value", also in category columns


def complete(style):
    """Fill in defaults and correct impossible combinations, so a style from a file or a macro is always usable."""
    old = dict(style or {})
    if "kind" in old and "scheme" not in old:  # written by 0.2.0 before symbology types existed
        old["scheme"] = old["kind"]
        old["symbology"] = "unique" if old["kind"] == "qual" else "graduated"
    s = {**DEFAULT, **{k: v for k, v in old.items() if k in DEFAULT}}
    s["symbology"] = s["symbology"] if s["symbology"] in SYMBOLOGY else "graduated"
    s["scheme"] = s["scheme"] if s["scheme"] in SCHEMES else "seq"
    if s["symbology"] == "graduated" and s["scheme"] == "qual":
        s["scheme"] = "seq"
    s["method"] = s["method"] if s["method"] in METHODS else "quantile"
    s["limits"] = sorted({float(x) for x in s["limits"]})[:MOST[s["scheme"]] - 1]
    if s["method"] == "manual" and not s["limits"]:
        s["method"] = "quantile"
    s["classes"] = min(MOST[s["scheme"]], max(3, int(s["classes"])))
    s["colour"] = int(s["colour"]) & 0xFFFFFF
    s["nodata"] = s["nodata"] if s["nodata"] in ("hatch", "grey", "white") else "hatch"
    s["background"] = s["background"] if s["background"] in ("white", "grey", "none") else "white"
    s["reverse"] = bool(s["reverse"])
    s["per"] = int(s["per"]) if s["per"] in PER else 1
    s["labels"] = s["labels"] if s["labels"] in LABELS else "none"
    s["label_size"] = int(s["label_size"]) if s["label_size"] in LABEL_SIZES else 6
    s["label_fit"] = bool(s["label_fit"])
    s["title"] = str(s["title"] or "").strip()  # empty: the column header
    s["scalebar"], s["north"], s["neighbours"] = bool(s["scalebar"]), bool(s["north"]), bool(s["neighbours"])
    if s["divide"] is None and s["divide_index"] is None or s["symbology"] != "graduated":
        s["divide"] = s["divide_index"] = None  # dividing only makes sense for numbers in classes
    fitting = palettes(s["scheme"], min(slots(s), MOST[s["scheme"]]))
    if s["palette"] not in fitting:
        s["palette"] = FIRST[s["scheme"]] if FIRST[s["scheme"]] in fitting else fitting[0]
    return s


def slots(style):
    """How many classes the legend must have room for, without 'no data'. The legend shrinks to the ones in use."""
    if style["symbology"] == "single":
        return 0
    if style["symbology"] == "unique" or style["method"] == "headtail":
        return MOST[style["scheme"]]
    return len(style["limits"]) + 1 if style["method"] == "manual" else style["classes"]


def palettes(kind, classes, hue="all", safe=False):
    """Names of the palettes that can show this many classes. hue: all, single or multi."""
    n = max(3, classes)
    return sorted((name for name, p in PALETTES.items()
                   if p["type"] == kind and str(n) in p["colours"] and (not safe or n in p["safe"])
                   and (kind != "seq" or hue == "all" or p["single"] == (hue == "single"))),
                  key=lambda name: (not PALETTES[name]["single"], name))


def colours(palette, size, n=None, reverse=False):
    """n colours, spread over the palette's version for `size` classes."""
    full = [int(c, 16) for c in PALETTES[palette]["colours"][str(max(3, size))]]
    full = full[::-1] if reverse else full
    n = size if n is None else n
    if n == len(full):
        return full
    return [full[len(full) // 2]] if n == 1 else [full[round(i * (len(full) - 1) / (n - 1))] for i in range(n)]


def roundest(a, b, strict=False):
    """The number with the fewest digits in [a, b), or in (a, b) when strict."""
    for digits in range(-math.floor(math.log10(max(abs(a), abs(b)))) - 1, 16):
        c = round(math.ceil(round(a * 10.0 ** digits, 6)) / 10.0 ** digits, max(digits, 0))
        if strict and c <= a:
            c = round(c + 10.0 ** -digits, max(digits, 0))
        if a <= c < b and not (strict and c == a):
            return c + 0.0
    return a


def _quantile(v, k):
    """Positions in the sorted values where classes of equal count end. Equal values stay together."""
    ends = {bisect_right(v, v[math.ceil(len(v) * i / k) - 1]) for i in range(1, k)}
    return sorted(e for e in ends if e < len(v))


def _natural(v, k):
    """Positions that minimise the squared distance to the class means (Fisher-Jenks), found exactly."""
    distinct = sorted(set(v))
    k = min(k, len(distinct))
    count, n = Counter(v), len(distinct)
    mean = sum(v) / len(v)
    w, s, q = [0.0], [0.0], [0.0]
    for x in distinct:
        w.append(w[-1] + count[x])
        s.append(s[-1] + count[x] * (x - mean))
        q.append(q[-1] + count[x] * (x - mean) ** 2)

    def cost(i, j):  # distinct values i to j-1 in one class
        return max(0.0, q[j] - q[i] - (s[j] - s[i]) ** 2 / (w[j] - w[i]))

    best, back = [cost(0, j) if j else 0.0 for j in range(n + 1)], []
    for c in range(2, k + 1):
        row, cut = [math.inf] * (n + 1), [0] * (n + 1)
        todo = [(c, n, c - 1, n - 1)]  # the best cut never moves left as j grows, which avoids trying every pair
        while todo:
            lo, hi, a, b = todo.pop()
            if lo > hi:
                continue
            j = (lo + hi) // 2
            row[j], cut[j] = min((best[i] + cost(i, j), i) for i in range(a, min(b, j - 1) + 1))
            todo += [(lo, j - 1, a, cut[j]), (j + 1, hi, cut[j], b)]
        best = row
        back.append(cut)
    ends, j = [], n
    for cut in reversed(back):
        j = cut[j]
        ends.append(bisect_right(v, distinct[j - 1]))
    return sorted(ends)


def snap(v, x, strict=False):
    """The roundest limit that puts exactly the same values below it as x does."""
    i = bisect_right(v, x)
    if i == 0 or i == len(v):
        return x
    return roundest(v[i - 1], v[i], strict)


def _cuts(v, k, method, strict=False):
    """Up to k-1 limits for sorted values."""
    if len(v) < 2 or v[0] == v[-1] or k < 2:
        return []
    if method == "headtail":
        found, part = [], v
        while len(part) > 1 and len(found) < k - 1 and part[0] != part[-1]:
            m = sum(part) / len(part)
            found.append(snap(v, m, strict))
            head = part[bisect_right(part, m):]
            if len(head) > 0.4 * len(part):  # no longer a few large values among many small ones
                break
            part = head
        return sorted(set(found))
    if method == "geometric":
        return sorted({snap(v, x, strict) for x in _geometric(v, k)} - {v[-1]})
    if method == "arithmetic":
        total = k * (k + 1) / 2  # class widths w, 2w, 3w and so on
        return _even(v[0], v[-1], [i * (i + 1) / 2 / total for i in range(1, k)])
    ends = _natural(v, k) if method == "natural" else _quantile(v, k)
    return [roundest(v[e - 1], v[e], strict) for e in ends]


def _geometric(v, k):
    """Class widths in a geometric series. The ratio is the one that gives the most even class sizes."""
    lo, span, best = v[0], v[-1] - v[0], None
    for step in range(1, 160):
        for r in (1.03 ** step, 1.03 ** -step):
            w = span * (r - 1) / (r ** k - 1)
            cuts = [lo + w * (r ** i - 1) / (r - 1) for i in range(1, k)]
            ends = [bisect_right(v, c) for c in cuts]
            score = sum((b - a) ** 2 for a, b in zip([0] + ends, ends + [len(v)]))
            if best is None or score < best[0]:
                best = (score, cuts)
    return best[1]


def _even(lo, hi, shares):
    """Limits at the given shares of a range, rounded to about a twentieth of the smallest class."""
    step = (hi - lo) * min([b - a for a, b in zip([0] + shares, shares + [1])])
    digits = 1 - math.floor(math.log10(step))
    return [round(lo + (hi - lo) * x, digits) + 0.0 for x in shares]


def limits(values, style):
    """Upper limits between classes. A value equal to a limit belongs to the class below it."""
    v, k, method = sorted(values), style["classes"], style["method"]
    if method == "headtail":
        k = MOST[style["scheme"]]
    if method == "manual":
        return list(style["limits"])
    if not v:
        return []
    if style["scheme"] == "div":  # mirrored, so equal distances from the middle get equally strong colours
        m, half = style["middle"], k // 2
        d = sorted(abs(x - m) for x in v)
        if d[-1] == 0:
            far = []
        elif method == "equal":
            far = _even(0, d[-1], [(2 * i + 1) / k for i in range(half)] if k % 2 else [i / half for i in range(1, half)]) if half > 1 or k % 2 else []
        elif method == "arithmetic":
            far = _cuts([0.0] + d, half + k % 2, method)
        else:
            far = _cuts(d, half + k % 2, method, strict=True)
        if k % 2 == 0 and far and far[0] == 0:
            far = far[1:]
        both = [m - x for x in reversed(far)] + ([] if k % 2 else [m]) + [m + x for x in far]
        return sorted({float(f"{x:.12g}") for x in both})
    if v[0] == v[-1]:
        return []
    return _even(v[0], v[-1], [i / k for i in range(1, k)]) if method == "equal" else _cuts(v, k, method)


def divided(values, divisors, per=1):
    """values / divisors * per for each pair. None where either is not a number, or the divisor is 0."""
    out = []
    for v, d in zip(values, divisors):
        ok = isinstance(v, (int, float)) and isinstance(d, (int, float)) and d != 0
        out.append(v / d * per if ok else None)
    return out


def per_title(header, divisor, per=1):
    """'Cases per km²' or 'Cases per 100,000 Population'."""
    if not divisor:
        return header
    unit = re.fullmatch(r".*\((km²|km2|sq\.? ?km)\)\s*", divisor, re.I)
    name = "km²" if unit else divisor
    return t("legend.per", header=header, unit=name) if per == 1 else t("legend.per_many", header=header, per=f"{per:,}", unit=name)


def counts_like(values):
    """True when every value is a whole number of 0 or more, as counts of people or events are."""
    nums = [v for v in values if isinstance(v, (int, float))]
    return len(nums) > 1 and all(v >= 0 and float(v).is_integer() for v in nums) and max(nums) > 10


def short(x):
    """A number for a label on the map: whole numbers above 100, else three significant digits."""
    if isinstance(x, str):
        return x
    if abs(x) >= 100 or float(x).is_integer():
        return f"{round(x):,}"
    return f"{x:.3g}"


def number(x):
    return f"{x:,.10g}"


def labels(lim):
    if not lim:
        return [t("legend.all")]
    f = [number(x) for x in lim]
    return [t("legend.up_to", a=f[0])] + [t("legend.range", a=a, b=b) for a, b in zip(f, f[1:])] + [t("legend.over", a=f[-1])]


def parse_limits(text):
    """'10; 20,5; 30' to numbers. Raises ValueError when something is not a number."""
    return sorted({float(p.replace(",", ".")) for p in re.split(r"[;\s]+", text.strip()) if p})


class Scheme:
    """The classes for one column of cell values: labels, colours and counts, and the class of each value."""

    def __init__(self, cells, style):
        self.style = style = complete(style)
        self.categories, self.limits = None, []
        values = [x for x in map(self._value, cells) if x is not None]
        self.missing = len(cells) - len(values)
        kind, most = style["symbology"], MOST[style["scheme"]]
        if kind == "single":
            self.labels, self.colours = [], []
            self.counts = []
            return
        if kind == "unique":
            count = Counter(values)
            names = sorted(count, key=lambda x: (isinstance(x, str), x))
            rest = []
            if len(names) > most:  # the most common ones keep a colour, the others share grey
                keep = set(sorted(names, key=lambda x: -count[x])[:most - 1])
                names, rest = [x for x in names if x in keep], [x for x in names if x not in keep]
            self.categories = {x: i for i, x in enumerate(names)}
            self.categories.update({x: len(names) for x in rest})
            self.labels = [x if isinstance(x, str) else number(x) for x in names] + ([t("legend.other", n=len(rest))] if rest else [])
            size = min(most, max(3, len(names)))
            self.colours = (colours(style["palette"], size, len(names), style["reverse"]) if names else []) + ([OTHER] if rest else [])
        else:
            self.limits = limits(values, style)
            n = len(self.limits) + 1
            size = min(most, max(n, 3)) if style["method"] in ("manual", "headtail") else style["classes"]
            self.labels = labels(self.limits) if values else []
            self.colours = colours(style["palette"], size, n, style["reverse"]) if values else []
        counts = Counter(self.index(x) for x in values)
        self.counts = [counts[i] for i in range(len(self.labels))]

    def _value(self, cell):
        if isinstance(cell, (int, float)):
            return float(cell)
        if self.style["symbology"] == "unique" and isinstance(cell, str) and cell.strip().lower() not in MISSING:
            return cell.strip()
        return None

    def index(self, cell):
        """Class number of a cell, or None when it has no value. Single symbol: 0 for every cell."""
        if self.style["symbology"] == "single":
            return 0
        v = self._value(cell)
        if v is None:
            return None
        return self.categories[v] if self.categories is not None else bisect_left(self.limits, v)

    def fill(self, cell):
        """The colour for a cell, or None for no data."""
        if self.style["symbology"] == "single":
            return self.style["colour"]
        i = self.index(cell)
        return None if i is None else self.colours[i]
