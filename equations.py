"""Display equations as MathML. build_report.py converts each one to a native
Word (OMML) equation with Office's MML2OMML.XSL and numbers it automatically;
the text refers to them by key as {E:key}."""

NS = 'xmlns="http://www.w3.org/1998/Math/MathML"'


def mi(x, normal=False):
    return f'<mi mathvariant="normal">{x}</mi>' if normal else f"<mi>{x}</mi>"


def mo(x):
    return f"<mo>{x}</mo>"


def mn(x):
    return f"<mn>{x}</mn>"


def mt(x):
    return f"<mtext>{x}</mtext>"


def sub(base, s):
    return f"<msub><mrow>{base}</mrow><mrow>{s}</mrow></msub>"


def sup(base, s):
    return f"<msup><mrow>{base}</mrow><mrow>{s}</mrow></msup>"


def frac(a, b):
    return f"<mfrac><mrow>{a}</mrow><mrow>{b}</mrow></mfrac>"


def under(op, s):
    return f"<munder><mrow>{op}</mrow><mrow>{s}</mrow></munder>"


def underover(op, lo, hi):
    return f"<munderover><mrow>{op}</mrow><mrow>{lo}</mrow><mrow>{hi}</mrow></munderover>"


APPLY = "<mo>&#x2061;</mo>"


def row(*xs):
    return "<mrow>" + "".join(xs) + "</mrow>"


def fence(x, l="(", r=")"):
    return f'<mrow><mo fence="true">{l}</mo>{x}<mo fence="true">{r}</mo></mrow>'


def math(*xs):
    return f"<math {NS}><mrow>" + "".join(xs) + "</mrow></math>"


MED = mi("median", True)
EQS = {
    # (1) cardinality bound under Rule 1
    "bound": math(mi("S"), mo("="), under(mo("&#x220F;"), row(mi("t"), mo("&#x2208;"), mi("T"))),
                  fence(mi("dom") + fence(mi("t")), "|", "|"),
                  mo("&#x2264;"), mn("4"), mo("&#xB7;"), mn("5"), mo("&#xB7;"), mn("200"),
                  mo("="), mn("4000")),
    # (2) throughput
    "thr": math(mi("&#x398;"), mo("="), frac(mi("N"), sub(mi("t"), mt("ingest")))),
    # (3) bytes per stored value
    "bpv": math(mi("b"), mo("="), frac(sub(mi("B"), mt("TSM")), row(mi("N"), mo("&#xB7;"), mi("V")))),
    # (4) speed-up, defined so that R > 1 favours CATS
    "speed": math(sub(mi("R"), mi("&#x398;")), mo("="),
                  frac(row(MED, fence(sub(mi("&#x398;"), mt("CATS")))),
                       row(MED, fence(sub(mi("&#x398;"), mt("base"))))),
                  mo(","), mo("&#x2003;"),
                  sub(mi("R"), mi("T")), mo("="),
                  frac(row(MED, fence(sub(mi("T"), mt("base")))),
                       row(MED, fence(sub(mi("T"), mt("CATS")))))),
    # (5) p95 as implemented: rank r = 1 + round(0.95 (n - 1))
    "p95": math(sub(mi("T"), mt("p95")), mo("="), sub(mi("T"), fence(mi("r"))), mo(","), mo("&#x2003;"),
                mi("r"), mo("="), mn("1"), mo("+"),
                fence(row(mn("0.95"), fence(row(mi("n"), mo("&#x2212;"), mn("1")))), "&#x230A;", "&#x2309;")),
    # (6) rollup error
    "err": math(mi("&#x3B5;"), mo("="), under(mi("max", True), mi("w")), APPLY,
                fence(row(mi("f"), fence(sub(mi("x"), mt("rollup,") + mi("w"))), mo("&#x2212;"),
                          mi("f"), fence(sub(mi("x"), mt("raw,") + mi("w")))), "|", "|")),
    # (7) cardinality with an extra tag of m values per device
    "dm": math(mi("S"), mo("="), mi("D"), mo("&#xB7;"), mi("m")),
    # (8) storage and latency as functions of cardinality
    "card": math(mi("B"), fence(mi("S")), mo("="), sub(mi("B"), mn("0")), mo("+"), mi("&#x3B2;"), mi("S"),
                 mo(","), mo("&#x2003;"), mi("T"), fence(mi("S")), mo("="), mi("a"), sup(mi("S"), mi("p"))),
    # (9) batching model
    "batch": math(frac(mn("1"), row(mi("&#x398;"), fence(mi("B")))), mo("="), sub(mi("t"), mi("p")),
                  mo("+"), frac(sub(mi("t"), mi("r")), mi("B"))),
    # (10) selectivity model
    "sel": math(mi("T"), fence(mi("P")), mo("="), sub(mi("T"), mn("0")), mo("+"), mi("&#x3BA;"), mi("P")),
    # (11) Proposition 1
    "prop1": math(frac(mn("1"), mi("k")),
                  underover(mo("&#x2211;"), row(mi("i"), mo("="), mn("1")), mi("k")),
                  sub(mi("m"), mi("i")), mo("="), frac(mn("1"), row(mi("k"), mi("n"))),
                  underover(mo("&#x2211;"), row(mi("i"), mo("="), mn("1")), mi("k")),
                  underover(mo("&#x2211;"), row(mi("j"), mo("="), mn("1")), mi("n")),
                  sub(mi("x"), row(mi("i"), mi("j")))),
    # (12) Proposition 2
    "prop2": math(under(mi("max", True), mi("i")), APPLY, sub(mi("m"), mi("i")), mo("&#x2264;"),
                  under(mi("max", True), row(mi("i"), mo(","), mi("j"))), APPLY,
                  sub(mi("x"), row(mi("i"), mi("j")))),
}
