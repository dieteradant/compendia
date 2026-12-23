"""Checks for the markup converter. usage: python3 tests/test_wikitext.py"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import wikitext, glyphs

def plain(src):
    """Convert and decode; small characters are shown as ^x and _x, links as <label>."""
    b = wikitext.convert(src, lambda t: 1)[0]; out = []; i = 0
    while i < len(b):
        c = b[i]; i += 1
        if c == 4: i += 3; out.append("<")
        elif c < 32: out.append({5: ">", 10: "\n", 3: "* "}.get(c, ""))
        else:
            g = c - 0x20
            if c >= 0xF0: g = 0xD0 + (c - 0xF0) * 256 + b[i]; i += 1
            g = glyphs.GLYPHS[g]; out.append("%s%s" % glyphs.SMALL_OF[g] if g in glyphs.SMALL_OF else g)
    return "".join(out).strip()

CASES = [
    ("C<sub>''n''</sub>H<sub>2''n''+2</sub>", "C_nH_2_n_+_2"),
    ("10<sup>−23</sup> s, 5 km²", "10^-^2^3 s, 5 km^2"),
    ("Cr<sub>2</sub>O<sub>7</sub><sup>2-</sup>", "Cr_2O_7^2^-"),
    ("<sup>[[uranium|238]]</sup>U", "<^2^3^8>U"),
    ("{{chem2|SO4(2-)}} {{chem|H|2|O}} {{chem2|Na+}} <ce>H2SO4</ce>", "SO_4^2^- H_2O Na^+ H_2SO_4"),
    ("{{chem2|2H2 + O2 -> 2[[water|H2O]]}}", "2H_2 + O_2 → 2<H_2O>"),
    ("1.6{{e|-19}}, {{val|1.2|e=5}}", "1.6 × 10^-^1^9, 1.2 × 10^5"),
    ("the 18<sup>th</sup> century", "the 18th century"),
    ("Mayr.<ref>x</ref><sup>p273</sup> Next", "Mayr. Next"),
    ("fact<sup>[1]</sup>.", "fact."),
    ("'''Yun''' ({{lang|ko|尹日善}}; {{lang|ko|尹}}, October 5)", "Yun (October 5)"),
    ("'''Name ''' {{x}} is", "Name is"),
    ("{{Stats}}\n|-\n|1980||rowspan=\"9\"|[[Iwata|Yamaha]]||17\n|-\n|1981||18\n{{end}}\nText", "* 1980 · <Yamaha> · 17\n* 1981 · 18\nText"),
    ("{|\n|-\n| a || b\n=== Later ===\n|-\n| c\n|}", "* a · b\nLater\n* c"),
    ("{|\n| a\n== Never closed ==\nText here.\n* item", "* a\nNever closed\nText here.\n* item"),
    ("A&amp;amp;B", "A&B"),
    ("in [[B-flat major|B{{music|flat}} major]], C{{Music|sharp}}, F{{music|#}}, E{{music|natural}}, B{{music|bb}}, C{{sharp}}", "in <B♭ major>, C♯, F♯, E♮, B♭♭, C♯"),
    ("It has parts:{{Ordered list|[[Presto]], {{music|time|2|4}}|Trio in B{{music|flat}}|type=upper-roman}}End", "It has parts:\n1. <Presto>, 2/4\n2. Trio in B♭\nEnd"),
    ("Trio, {{music|time|3|4}}; Presto, {{Music|cut-time}}; the {{Time signature|4|4}} beat", "Trio, 3/4; Presto, 2/2; the 4/4 beat"),
    (r":<math>x = \frac{-b \pm \sqrt{b^2-4ac}}{2a}</math>", "x = (−b ± √(b^2 − 4ac)) / (2a)"),
    (r"so <math>\sum_{i=1}^{n} x_i</math>.", "so ∑_i_=_1^n x_i."),
    (r"<math>E = \frac{1}{2}mv^2</math>, <math>10^{-3}</math>", "E = 1/2 mv^2, 10^-^3"),
    (r"<math>\{x \in \mathbb{R} \mid x > 0\}</math> {{nowrap|<math>|a|=[b]</math>}}", "{x ∈ ℝ | x > 0} |a| = [b]"),
    (r":<math>\begin{align} a &= b+c \\ &= d \end{align}</math>", "a = b + c\n= d"),
    (r"<math>\lim_{x \to 0} f'(x) = \begin{pmatrix} 1 & 2 \\ 3 & 4 \end{pmatrix}</math>", "lim_x_→_0 f′(x) = (1, 2; 3, 4)"),
    (r"<math>\unheardof{x}</math>", "[formula]"),
    (r"theorem,<blockquote><math>m^2 \equiv 1 \pmod{n}</math></blockquote>we must", "theorem,\nm^2 ≡ 1 (mod n)\nwe must"),
    (r'So <math display="block">a = b</math>. Then', "So\na = b.\nThen"),
    (r"with<math>n</math>, the <math>n</math>th", "with n, the nth"),
]
bad = 0
for src, want in CASES:
    got = plain(src)
    if got != want: bad += 1; print(f"FAIL {src!r}\n  want {want!r}\n  got  {got!r}")
print(f"{len(CASES) - bad} of {len(CASES)} converter checks pass"); sys.exit(bad > 0)
