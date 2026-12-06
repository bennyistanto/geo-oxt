import itertools
import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "pythonpath"))
from locationmaps import style as st  # noqa: E402

SETS = {"empty": [], "one": [5.0], "same": [5.0] * 9, "mostly zero": [0.0] * 8 + [1.0], "signs": [-3.0, -1.0, 0.0, 2.0],
        "hundred": [float(i) for i in range(1, 101)], "close": [1010.0, 1020.0, 1031.0, 1042.0, 1055.0, 1060.0],
        "tiny": [1e-7 * i for i in range(30)], "huge": [3e11 * i + 7 for i in range(30)], "skewed": [1.07 ** i for i in range(150)],
        "negative": [-float(i) for i in range(1, 60)]}


def scheme(cells, **kw):
    return st.Scheme(cells, kw)


@pytest.mark.parametrize("name", SETS)
@pytest.mark.parametrize("method", ["quantile", "equal", "natural", "headtail", "geometric", "arithmetic"])
@pytest.mark.parametrize("kind", ["seq", "div"])
def test_every_value_gets_one_class(name, method, kind):
    values = SETS[name]
    for k in range(3, st.MOST[kind] + 1):
        s = scheme(values, scheme=kind, method=method, classes=k)
        assert s.limits == sorted(set(s.limits)) and len(s.limits) < (st.MOST[kind] if method == "headtail" else k)
        assert len(s.labels) == len(s.colours) == len(s.counts) == (len(s.limits) + 1 if values else 0)
        assert len(set(s.labels)) == len(s.labels) and len(set(s.colours)) == len(s.colours)
        assert sum(s.counts) == len(values) and s.missing == 0


def test_equal_count():
    s = scheme(SETS["hundred"])
    assert s.limits == [20, 40, 60, 80] and s.counts == [20] * 5
    assert s.index(20.0) == 0 and s.index(21.0) == 1 and s.index(100.0) == 4
    assert scheme(SETS["close"], classes=3).counts == [2, 2, 2]  # close together, and still separated


def test_equal_interval():
    assert scheme(SETS["hundred"] + [0.0], method="equal").limits == [20, 40, 60, 80]


def spread(groups):
    return sum(sum((x - sum(g) / len(g)) ** 2 for x in g) for g in groups)


def test_natural_breaks_are_the_best_possible():
    rnd = random.Random(1)
    for _ in range(150):
        v = sorted(round(rnd.choice([rnd.gauss(0, 1), rnd.gauss(9, 2)]), 1) for _ in range(rnd.randint(4, 10)))
        k = rnd.randint(2, 4)
        if len(set(v)) < k:
            continue
        ends = st._natural(v, k)
        got = [v[a:b] for a, b in zip([0] + ends, ends + [len(v)])]
        best = min(spread([v[a:b] for a, b in zip((0,) + c, c + (len(v),))]) for c in itertools.combinations(range(1, len(v)), k - 1))
        assert len(got) == k and spread(got) == pytest.approx(best, abs=1e-9)


def test_diverging_is_symmetric_around_the_middle():
    values = [-2.0, 1.0, 4.0, 10.0, 30.0, 12.0, 7.0, -9.0, 3.0]
    for method, k, m in itertools.product(["quantile", "equal", "natural", "geometric", "arithmetic"], range(3, 12), [0.0, 5.0, 0.1]):
        s = scheme(values, scheme="div", method=method, classes=k, middle=m)
        assert [x - m for x in s.limits] == pytest.approx([m - x for x in reversed(s.limits)])
        assert (m in s.limits) == (k % 2 == 0)
        assert k % 2 == 0 or s.index(m) == len(s.limits) // 2
        full = st.colours("RdBu", k)
        assert (s.colours[0], s.colours[-1]) == (full[0], full[-1])


def test_manual_limits():
    s = scheme([1.0, 10.0, 11.0, 99.0, ""], method="manual", limits=[50, 10])
    assert s.labels == ["up to 10", "10 to 50", "over 50"] and s.counts == [2, 1, 1] and s.missing == 1
    assert st.parse_limits("10; 20,5  30;") == [10, 20.5, 30]
    with pytest.raises(ValueError):
        st.parse_limits("10; abc")
    two = scheme([1.0, 2.0], method="manual", limits=[1.5])
    assert len(two.colours) == 2 == len(set(two.colours))


def test_categories():
    cells = ["Crisis", "Stressed", "Crisis ", "", "n/a", "Minimal", 3.0]
    s = scheme(cells, symbology="unique", scheme="qual", classes=5)
    assert s.labels == ["3", "Crisis", "Minimal", "Stressed"] and s.counts == [1, 2, 1, 1] and s.missing == 2
    assert s.index("Crisis ") == 1 and s.index("N/A") is None
    many = scheme([f"c{i:02}" for i in range(15)] + ["c00", "c01"], symbology="unique", scheme="qual")
    assert len(many.labels) == 12 and many.labels[-1] == "other (4)" and many.colours[-1] == st.OTHER and many.counts[:2] == [2, 2]
    ordered = scheme([1.0, 3.0, 2.0, 3.0], symbology="unique", scheme="seq", palette="Reds")
    assert ordered.labels == ["1", "2", "3"] and ordered.colours == st.colours("Reds", 3)
    assert scheme(["text", 1.0, 2.0]).missing == 1  # text is no data for numbers


def test_palettes():
    assert st.palettes("seq", 5, "single") == ["Blues", "Greens", "Greys", "Oranges", "Purples", "Reds"]
    assert len(st.palettes("seq", 5, "multi")) == 12 and len(st.palettes("seq", 5)) == 18
    assert st.palettes("qual", 12) == ["Paired", "Set3"] and st.palettes("seq", 10) == []
    assert "RdYlGn" in st.palettes("div", 5) and "RdYlGn" not in st.palettes("div", 5, safe=True)
    assert st.colours("Blues", 5, reverse=True) == st.colours("Blues", 5)[::-1]


@pytest.mark.parametrize("bad", [None, {}, {"symbology": "x", "scheme": "y"}, {"palette": "RdBu"}, {"classes": 99}, {"classes": 12, "scheme": "qual"},
                                 {"symbology": "unique", "scheme": "qual", "palette": "Set2", "classes": 12}, {"kind": "qual"}, {"kind": "div", "palette": "PuOr"}, {"method": "manual"}, {"unknown": 1}])
def test_any_style_becomes_usable(bad):
    s = st.complete(bad)
    assert s["palette"] in st.palettes(s["scheme"], min(st.slots(s), st.MOST[s["scheme"]])) and set(s) == set(st.DEFAULT)


def test_roundest():
    assert [st.roundest(*x) for x in ((20, 21), (6.32, 6.41), (1010, 1020), (0, 1), (-5.2, -4.9), (-30, -20), (0.00123, 0.0019))] == \
        [20, 6.4, 1010, 0, -5, -30, 0.0013]
    rnd = random.Random(2)
    for _ in range(3000):
        a = rnd.uniform(-1, 1) * 10 ** rnd.randint(-6, 9)
        b = a + abs(rnd.gauss(0, 1)) * 10 ** rnd.randint(-4, 6) + 1e-6 * abs(a)
        assert a <= st.roundest(a, b) < b and a < st.roundest(a, b, strict=True) < b


def test_old_styles_still_work():
    assert st.complete({"kind": "qual", "palette": "Set3"})["symbology"] == "unique"
    assert st.complete({"kind": "div", "palette": "PuOr"})["scheme"] == "div" and st.complete({"kind": "div"})["symbology"] == "graduated"


def test_single_symbol():
    s = scheme([1.0, "", "x"], symbology="single", colour=0x123456)
    assert s.labels == [] and {s.fill(c) for c in (1.0, "", "x")} == {0x123456}


def test_head_tail_breaks():
    v = [float(x) for x in [1] * 50 + [2] * 20 + [5] * 10 + [20] * 5 + [100] * 2 + [1000]]  # a heavy tail
    s = scheme(v, method="headtail")
    m1 = sum(v) / len(v)
    assert s.counts[0] == sum(x <= m1 for x in v) and len(s.labels) >= 3 and s.counts[-1] >= 1
    assert scheme([float(i) for i in range(100)], method="headtail").counts == [50, 50]  # not heavy-tailed: one split


def test_geometric_and_arithmetic_widths_grow():
    v = [1.07 ** i for i in range(120)]
    g = scheme(v, method="geometric", classes=5).limits
    widths = [b - a for a, b in zip([v[0]] + g, g + [v[-1]])]
    assert all(b > a for a, b in zip(widths, widths[1:]))
    a = scheme([float(i) for i in range(151)], method="arithmetic", classes=5).limits
    assert a == [10, 30, 60, 100]


def test_divided():
    assert st.divided([10, "x", 5, 7, 3.0], [2, 4, 0, "", 1000], 100000) == [500000.0, None, None, None, 300.0]


@pytest.mark.parametrize("divisor,per,title", [("Area (km²)", 1, "Cases per km²"), ("Area (km2)", 100, "Cases per 100 km²"),
                                               ("Population", 100000, "Cases per 100,000 Population"), (None, 1, "Cases"),
                                               ("Households", 1, "Cases per Households")])
def test_per_title(divisor, per, title):
    assert st.per_title("Cases", divisor, per) == title


def test_counts_like():
    assert st.counts_like([0, 12, 340.0, "n/a"])
    assert not st.counts_like([0.5, 12, 340])
    assert not st.counts_like([1, 2, 3])  # too small to tell
    assert not st.counts_like([-4, 12, 340])


@pytest.mark.parametrize("x,text", [(12345.6, "12,346"), (3.0, "3"), (0.123456, "0.123"), (45.678, "45.7"), ("3 Crisis", "3 Crisis"), (-250.4, "-250")])
def test_short(x, text):
    assert st.short(x) == text


def test_new_settings_are_checked():
    s = st.complete({"divide": "Population", "per": 100000, "labels": "both", "label_size": 7, "label_fit": 0})
    assert (s["divide"], s["per"], s["labels"], s["label_size"], s["label_fit"]) == ("Population", 100000, "both", 7, False)
    s = st.complete({"per": 7, "labels": "everything", "label_size": 40})
    assert (s["per"], s["labels"], s["label_size"]) == (1, "none", 6)
    assert st.complete({"symbology": "unique", "divide": "Population"})["divide"] is None  # only classes of numbers are divided


def test_divided_values_in_scheme():
    values = st.divided([10, 20, 30, 40, 5], [1, 2, 3, 0, 1], 1)
    sch = st.Scheme(values, {"classes": 3, "method": "equal"})
    assert sch.missing == 1 and sum(sch.counts) == 4


def test_neighbours_are_on_unless_switched_off():
    assert st.complete(None)["neighbours"] is True
    assert st.complete({"neighbours": 0})["neighbours"] is False
    assert st.complete({"scalebar": True})["neighbours"] is True  # maps saved before the setting get neighbours
