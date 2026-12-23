"""TeX formulas (<math>) -> one-line text with the disc font's small raised and lowered characters.

\\frac{a+b}{2} becomes (a + b) / 2, \\sum_{i=1}^n x_i keeps its limits as small characters. Rows of
aligned formulas are separated by "\\n". Raises Unknown when a formula cannot be written sensibly.
"""
import re, unicodedata
from glyphs import raised, lowered, encode, MARKED, BARS, CODE, GLYPHS

class Unknown(Exception): pass

SYM = dict(l.split() for l in """alpha α|beta β|gamma γ|delta δ|epsilon ε|varepsilon ε|zeta ζ|eta η|theta θ|vartheta θ|iota ι|kappa κ|varkappa κ|lambda λ|mu μ|nu ν|xi ξ
omicron ο|pi π|varpi π|rho ρ|varrho ρ|sigma σ|varsigma ς|tau τ|upsilon υ|phi φ|varphi φ|chi χ|psi ψ|omega ω|Gamma Γ|Delta Δ|Theta Θ|Lambda Λ|Xi Ξ|Pi Π|Sigma Σ|Upsilon Υ|Phi Φ|Psi Ψ|Omega Ω
Alpha Α|Beta Β|Epsilon Ε|Zeta Ζ|Eta Η|Iota Ι|Kappa Κ|Mu Μ|Nu Ν|Rho Ρ|Tau Τ|Chi Χ|infty ∞|partial ∂|nabla ∇|hbar ℏ|hslash ℏ|ell ℓ|Re Re|Im Im|aleph ℵ|emptyset ∅|varnothing ∅|O ∅|imath i|jmath j|AA Å
forall ∀|exists ∃|exist ∃|infin ∞|empty ∅|bull •|beth ℶ|gimel ℷ|nexists ∄|neg ¬|lnot ¬|angle ∠|measuredangle ∠|triangle △|vartriangle △|square □|Box □|Diamond ◊|degree °|prime ′|dagger †|ddagger ‡|top ⊤|bot ⊥|surd √|S §|P ¶|copyright ©|pounds £|euro €|sharp ♯|flat ♭|natural ♮
ldots …|dots …|cdots …|vdots …|ddots …|dotsc …|dotsb …|dotso …|dotsm …|dotsi …|lfloor ⌊|rfloor ⌋|lceil ⌈|rceil ⌉|langle ⟨|rangle ⟩|lbrace {|rbrace }|lbrack [|rbrack ]|vert ||lvert ||rvert ||mid_ ||backslash \\|colon :
Vert ‖|lVert ‖|rVert ‖|N ℕ|R ℝ|Z ℤ|Q ℚ|C ℂ|reals ℝ|Reals ℝ|natnums ℕ|Complex ℂ|cnums ℂ|therefore ∴|because ∵|checkmark ✓|star *|ast *|bullet •|complement ∁|wp ℘|eth ð""".replace("vert ||lvert ||rvert ||mid_ ||", "vert \x01|lvert \x01|rvert \x01|").replace("\n", "|").split("|"))
SYM = {k: v.replace("\x01", "|") for k, v in SYM.items()}
# relations and operators: written with a space on both sides
REL = dict(l.split() for l in """times ×|cdot ·|div ÷|pm ±|mp ∓|plusmn ±|le ≤|leq ≤|leqslant ≤|ge ≥|geq ≥|geqslant ≥|ne ≠|neq ≠|approx ≈|sim ∼|simeq ≃|cong ≅|equiv ≡|propto ∝|varpropto ∝|ll ≪|gg ≫|lt <|gt >
to →|rightarrow →|longrightarrow →|leftarrow ←|gets ←|longleftarrow ←|leftrightarrow ↔|longleftrightarrow ↔|Rightarrow ⇒|Longrightarrow ⇒|implies ⇒|Leftarrow ⇐|impliedby ⇐|Leftrightarrow ⇔|Longleftrightarrow ⇔|iff ⇔|mapsto ↦|longmapsto ↦|uparrow ↑|downarrow ↓|rightleftharpoons ⇌|leftrightharpoons ⇌|rightharpoonup →|hookrightarrow →|rarr →|larr ←|Rarr ⇒|rArr ⇒|hArr ⇔|harr ↔
in ∈|isin ∈|notin ∉|ni ∋|cup ∪|cap ∩|bigcup_ ∪|subset ⊂|subseteq ⊆|subsetneq ⊂|sub ⊂|sube ⊆|supset ⊃|supseteq ⊇|setminus ∖|smallsetminus ∖|land ∧|wedge ∧|and ∧|lor ∨|vee ∨|or ∨|oplus ⊕|otimes ⊗|circ ∘|perp ⊥|parallel ∥|mid \x01|vdash ⊢|models ⊨|vDash ⊨|prec ≺|succ ≻|preceq ≼|succeq ≽|triangleq ≜|doteq ≐|asymp ≍|lesssim ≲|gtrsim ≳|nmid ∤|not\x02 ¬|ltimes ⋉|rtimes ⋊|bmod mod|odot ⊙|ominus ⊖|triangleleft ◁|triangleright ▷|sqcup ⊔|sqcap ⊓|uplus ⊎|curlyvee ⋎|curlywedge ⋏|Vdash ⊩|dashv ⊣|coloneqq :=|veebar ⊻|swarrow ↙|nearrow ↗|nRightarrow not⇒|approxeq ≈|thickapprox ≈|thicksim ∼""".replace("\n", "|").split("|"))
REL = {k: v.replace("\x01", "|") for k, v in REL.items()}
BIG = {"sum": "∑", "prod": "∏", "coprod": "∐", "int": "∫", "iint": "∬", "iiint": "∭", "oint": "∮", "bigcup": "∪", "bigcap": "∩", "bigoplus": "⊕", "bigotimes": "⊗", "bigvee": "∨", "bigwedge": "∧", "intop": "∫", "iiiint": "∬∬"}
FUN = set("sin cos tan cot sec csc arcsin arccos arctan sinh cosh tanh coth log ln lg exp lim limsup liminf max min sup inf det dim ker gcd deg arg hom Pr sgn mod lcm sech csch arccot".split())
GAP = " \ue620 "                          # a wide space that the clean-up of ordinary text leaves alone
SPACE = {",": " ", ";": " ", ":": " ", ">": " ", " ": " ", "quad": GAP, "qquad": GAP, "!": "", "thinspace": " ", "enspace": " ", "\n": " ", "/": ""}
TEXT = {"text", "mbox", "textrm", "textit", "textbf", "hbox", "textsf", "texttt", "textnormal"}
PLAIN = {"mathrm", "mathbf", "mathit", "mathsf", "mathtt", "mathcal", "mathfrak", "mathscr", "boldsymbol", "bm", "pmb", "operatorname", "operatorname*", "boxed", "cancel", "bcancel", "xcancel", "overleftrightarrow", "overparen", "overarc", "bold", "emph",
         "phantom_", "mathop", "mathbin", "mathrel", "mathord", "mathopen", "mathclose", "mathpunct", "mathinner", "smash", "underline", "overbrace", "underbrace", "definecolor_", "rm_", "fbox", "Bbb_"}
DROP = {"displaystyle", "textstyle", "scriptstyle", "scriptscriptstyle", "limits", "nolimits", "rm", "bf", "it", "cal", "sf", "tt", "big", "Big", "bigg", "Bigg", "bigl", "bigr", "Bigl", "Bigr", "biggl", "biggr", "Biggl", "Biggr",
        "bigm", "Bigm", "left", "right", "middle", "nonumber", "notag", "hline", "hfill", "noindent", "strut", "mathstrut", "allowbreak", "nobreak", "large", "Large", "LARGE", "small", "tiny", "huge", "normalsize", "cr_"}
MARK = {"bar": "\u0304", "overline": "\u0304", "hat": "\u0302", "widehat": "\u0302", "tilde": "\u0303", "widetilde": "\u0303", "dot": "\u0307", "ddot": "\u0308", "vec": "\u20d7", "overrightarrow": "\u20d7", "acute": "\u0301", "grave": "\u0300", "check": "\u030c", "breve": "\u0306", "mathring": "\u030a"}
BB = dict(zip("RNZQCPH", "ℝℕℤℚℂℙℍ"))
NEG = {"=": "≠", "∈": "∉", "≡": "≢", "∃": "∄", "⊂": "⊄", "|": "∤", "⊆": "⊈", "<": "≮", ">": "≯", "≤": "≰", "≥": "≱", "∥": "∦", "∼": "≁", "≈": "≉", "≅": "≇"}

TOK = re.compile(r"\\((?:operatorname|tag|hspace|vspace)\*|[a-zA-Z]+|.|\n)|(\s+)|(.)", re.S)
def lex(s):
    out = []
    for m in TOK.finditer(s):
        if m[1] is not None: out.append("\\" + m[1])
        elif m[2]: out.append(" ")
        else: out.append(m[3])
    return out

SP = "\x03"                                  # a space the layout wants, merged with its neighbours at the end
def group(s): return s.replace(SP, " ").strip()
def bare(s): return group(s).replace("\x04", "").replace("\x05", "")
def simple(s, product=False):
    """True when a fraction or root can take s without brackets."""
    s = group(s)
    if re.fullmatch(r"[\d.,]+[!%]?|\w!?|[^\W\d_]{4,}", s): return True
    if product and re.fullmatch(r"[(\[][^()\[\]]*[)\]][\ue100-\ue2ff¹²³]+", s): return True
    d = 0
    for i, c in enumerate(s):                # one bracketed whole?
        d += c in "(["; d -= c in ")]"
        if d == 0 and i < len(s) - 1: break
    else:
        if s[:1] in "([": return True
    core = "".join(c for c in s if not is_small(c))
    if re.fullmatch(r"[d∂Δδ][^\W\d_]|√([^\W_]|\d+)", core): return True
    if s[0] == "√" and s[1:2] == "(" and simple(s[1:]): return True
    if re.fullmatch(r"[^\W\d_]|[\d.]+|[^\W\d_][()].*\)|∞", core) and " " not in s: return True
    return product and not re.search(r"[ +−=/<>]", s)
def is_small(c): return "\ue100" <= c < "\ue500" or c in "¹²³′″°\u0304\u0302\u0303\u0307\u0308\u20d7"
def script(up, s):
    s = bare(s)
    if not s: return ""
    if up and s in ("∘", "°"): return "°"
    if up and re.fullmatch(r"[′]+|†|‡|\*", s): return s
    s = re.sub(r"^([−+±]) ", r"\1", s)
    t = re.sub(r" *([+−=<>≤≥→∈≠,;:|×·/]) *", r"\1", s)
    r = (raised if up else lowered)(t)
    if r is not None: return r
    if len(s) == 1 or re.fullmatch(r"[^\W_¹²³]+", s): return ("^" if up else "_") + s
    return ("^(" if up else "_(") + s + ")"

class P:
    def __init__(s, src): s.t = lex(src); s.i = 0; s.depth = 0
    def peek(s): return s.t[s.i] if s.i < len(s.t) else None
    def skip(s):
        while s.peek() == " ": s.i += 1
    def arg(s):
        """One argument: {...} or a single token."""
        s.skip(); c = s.peek()
        if c is None: return ""
        if c == "{": s.i += 1; r = s.seq(("}",)); s.i += 1; return r
        if c in ("}", "&", "\\\\", "\\end", "\\right"): return ""
        return s.atom()
    def raw(s):
        """The text of a {...} argument, not read as mathematics."""
        s.skip()
        if s.peek() != "{":
            c = s.peek() or ""; s.i += 1; return c.lstrip("\\")
        s.i += 1; d = 1; out = []
        while s.i < len(s.t):
            c = s.t[s.i]; s.i += 1
            if c == "{": d += 1; continue
            if c == "}":
                d -= 1
                if not d: break
                continue
            if c == "$": continue
            if c[0] == "\\" and len(c) > 1:
                n = c[1:]; out.append(SYM.get(n) or REL.get(n) or SPACE.get(n) or (n if n in "%$&#_{}" else "")); continue
            out.append("–" if c == "~~" else " " if c == "~" else c)
        return "".join(out)
    def opt(s):
        s.skip()
        if s.peek() != "[": return None
        s.i += 1; r = s.seq(("]",)); s.i += 1; return r
    def seq(s, stop=()):
        s.depth += 1
        if s.depth > 60: raise Unknown("depth")
        out = ""
        while (c := s.peek()) is not None and c not in stop:
            if c in ("^", "_") or c == "'": out = s.scripts(out); continue
            if c == "\\over" or c == "\\atop":
                s.i += 1; s.depth -= 1; b = s.seq(stop); return frac(out, b)
            if c == "\\choose": s.i += 1; s.depth -= 1; b = s.seq(stop); return f"({group(out)} choose {group(b)})"
            a = s.atom(); out = join(out, a)
        s.depth -= 1; return out
    def scripts(s, base):
        sup = sub = None; primes = ""
        while (c := s.peek()) in ("^", "_", "'", " "):
            if c == " ":
                j = s.i
                while j < len(s.t) and s.t[j] == " ": j += 1
                if j < len(s.t) and s.t[j] in ("^", "_", "'"): s.i = j; continue
                break
            s.i += 1
            if c == "'": primes += "′"
            elif c == "^": sup = (sup or "") + s.arg()
            else: sub = (sub or "") + s.arg()
        big = base.rstrip(SP)[-1:] in "∑∏∫∬∭∮∪∩⊕⊗∐∨∧" and base.rstrip(SP) != "" or re.search(r"(lim|max|min|sup|inf)" + SP + "*$", base)
        gap = SP if big or base.endswith(SP) else ""
        base = base.rstrip(SP)
        return base + primes + (script(False, sub) if sub else "") + (script(True, sup) if sup else "") + gap
    def env(s, name):
        """Rows and cells up to \\end{name}."""
        rows, row = [], [""]
        while (c := s.peek()) is not None:
            if c == "\\end": s.i += 1; s.raw(); break
            if c == "&": s.i += 1; row.append(""); continue
            if c in ("\\\\", "\\cr"): s.i += 1; s.opt(); rows.append(row); row = [""]; continue
            n = s.i; d = s.depth; row[-1] = join(row[-1], s.seq(("&", "\\\\", "\\cr", "\\end"))); s.depth = d
            if s.i == n: s.i += 1
        rows.append(row); rows = [[group(x) for x in r] for r in rows]; rows = [r for r in rows if any(r)]
        if name == "matrix" and len(rows) == 1 and len(rows[0]) == 1: return rows[0][0]
        if "matrix" in name or name == "array" and any(len(r) > 1 for r in rows):
            o, c = {"pmatrix": "()", "vmatrix": "||", "Vmatrix": "‖‖", "Bmatrix": "{}"}.get(name, "[]" if name != "array" else ("", ""))
            return o + "; ".join(", ".join(r) for r in rows) + c
        if name.endswith("cases"): return "{ " + "; ".join(", ".join(x.rstrip(",; ") for x in r if x) for r in rows)
        return "\n".join(group("".join(join_all(r))) for r in rows)
    def atom(s):
        c = s.t[s.i]; s.i += 1
        if c == " ": return ""
        if c == "{": r = s.seq(("}",)); s.i += 1; return r
        if c == "}": return ""
        if c == "~": return " "
        if c == "&": return ""
        if c == "-": return SP + "−" + SP
        if c in "+=<>": return SP + c + SP
        if c == ",": return "," + SP
        if c == ";": return ";" + SP
        if c == "*": return "*"
        if c[0] != "\\" or c == "\\": return c
        n = c[1:]
        if n in SPACE: return SPACE[n]
        if n == "\\": s.opt(); return "\n"
        if n in "{}%$&#_|": return "‖" if n == "|" else n
        if n in ("left", "right", "middle") or n.lower().startswith("big") and n not in BIG:
            s.skip(); d = s.peek()
            if d == ".": s.i += 1
            return ""
        if n in SYM: return SYM[n]
        if n == "frown": return ""
        if n in REL: return SP + REL[n].replace("not", "not ") + SP
        if n in BIG: return SP + BIG[n]
        if n in FUN: return SP + n + SP
        if n in ("frac", "dfrac", "tfrac", "cfrac", "sfrac", "nicefrac"): a = s.arg(); return frac(a, s.arg())
        if n in ("binom", "tbinom", "dbinom"): a = s.arg(); return f"({group(a)} choose {group(s.arg())})"
        if n == "sqrt":
            k = s.opt(); x = group(s.arg()); k = script(True, k) if k else ""
            return k + "√" + (x if simple(x) and not x.startswith("√") else x if x[:1] == "(" and simple(x) else f"({x})")
        if n in TEXT: return s.raw()
        if n in ("mathrm", "operatorname", "operatorname*", "mathbf", "mathit", "rm") and s.peek() == "{":
            r = s.arg(); r = r.replace(SP + "−" + SP, "-") if re.fullmatch(r"[A-Za-z\s\x03−]+", r) else r
            return SP + r + SP if n.startswith("oper") else r
        if n in PLAIN: return s.arg()
        if n in ("mathbb", "Bbb"): return "".join(BB.get(x, x) for x in s.arg())
        if n in DROP: return ""
        if n in MARK: return mark(group(s.arg()), MARK[n])
        if n == "not": x = group(s.atom() if s.peek() != " " else (s.skip(), s.atom())[1]); return SP + NEG.get(x, "not " + x) + SP
        if n in ("overset", "stackrel"): a = group(s.arg()); b = s.arg(); return b.rstrip(SP) + (raised(a) or f" ({a})") + (SP if b.endswith(SP) else "")
        if n == "underset": a = s.arg(); b = s.arg(); return b.rstrip(SP) + script(False, a) + SP
        if n in ("xrightarrow", "xleftarrow"):
            u = s.opt(); a = group(s.arg()); r = "→" if n[1] == "r" else "←"
            return SP + r + (raised(a) or f" ({a}) " if a else "") + (script(False, u) if u else "") + SP
        if n == "pmod": return SP + f"(mod {group(s.arg())})"
        if n == "begin":
            e = s.raw().rstrip("*")
            if e in ("array", "alignat", "alignedat", "tabular"): s.opt(); s.raw()
            else: s.opt() if e not in ("cases", "smallmatrix") and "matrix" not in e else None
            return s.env(e)
        if n == "end": s.raw(); return ""
        if n == "color":
            s.raw(); return ""
        if n == "textcolor": s.raw(); return s.arg()
        if n in ("phantom", "vphantom", "hphantom", "hspace", "vspace", "label", "tag", "rule", "mathchoice", "tag*"): s.raw(); return ""
        if n == "sideset":                   # scripts to the left and right of a symbol
            a = s.arg(); b = s.arg(); return a + s.arg() + b
        if n == "substack": return s.arg().replace("\n", ", ")
        raise Unknown(n)

def join_all(r):
    out = ""
    for x in r: out = join(out + (SP if out else ""), x)
    return out
def join(a, b):
    """Put two pieces side by side; a fraction keeps a space from a neighbour."""
    if a and b and a[-1] not in " \n" + SP and b[0] not in " \n" + SP:
        if b[:1] == "\x04" or a[-1:] == "\x05":
            if re.match(r"[\w√(∑∫\x04]", b[0]) or b[0] == "\x04" and (a[-1].isalnum() or a[-1] in ")\x05" or is_small(a[-1])): return a + SP + b
    return a + b
def frac(a, b):
    a, b = group(a), group(b)
    if not a and not b: return ""
    if "\n" in a + b: raise Unknown("rows in a fraction")
    short = simple(a, True) and simple(b)
    if not simple(a, True): a = f"({a})"
    if not simple(b): b = f"({b})"
    return "\x04" + a + ("/" if short else " / ") + b + "\x05"
ADV = None
def overbar(s):
    """A bar of the right length in front of every character."""
    global ADV
    if ADV is None:                          # character widths, from the font the disc uses
        import os, struct
        d = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "font.bin"), "rb").read()
        ADV = {c: d[16 + 8 * i + 6] for i, c in enumerate(GLYPHS) if c}
    return "".join(BARS[min(22, max(3, ADV[c]))] + c if ADV.get(c) else c for c in s)
def mark(x, m):
    x = bare(x)
    if m == "\u0304": return overbar(x)
    if len(x) >= 1 and not is_small(x[0]):
        y = unicodedata.normalize("NFC", x[0] + m)
        if len(x) == 1 or all(is_small(c) for c in x[1:]):
            if y in CODE: return y + x[1:]
            if x[0] + m in MARKED: return MARKED[x[0] + m] + x[1:]
    return x

def convert(src):
    """Text of a formula; rows are separated by newlines."""
    import html
    src = html.unescape(html.unescape(src)); src = re.sub(r"<!--.*?-->", "", src, flags=re.S)
    p = P(src); out = ""
    while p.peek() is not None:
        n = p.i; out = join(out, p.seq())
        if p.i == n: p.i += 1
    out = out.replace("\x04", "").replace("\x05", "")
    out = re.sub(r"(^|[(\[{|,;=<>≤≥≈≡·×±/→⇒∈√‖\n]|\b(?:sin|cos|tan|log|ln|exp|lim))( |\x03)*([−+±])[ \x03]+", r"\1\2\3", out)      # a sign, not an operator
    out = out.replace(SP, " ")
    out = re.sub(r"\b(sin|cos|tan|cot|sec|csc|sinh|cosh|tanh|log|ln|exp|max|min|sup|inf|det|dim|ker|gcd|deg|arg|Pr|arcsin|arccos|arctan)([\ue100-\ue2ff¹²³]*) +\(", r"\1\2(", out)
    out = out.replace("...", "…"); out = re.sub(r"[ \t]{2,}", " ", out); out = re.sub(r" ([,;.)\]])", r"\1", out); out = re.sub(r"([(\[⌊⌈⟨]) ", r"\1", out); out = re.sub(r" ([⌋⌉⟩])", r"\1", out)
    out = re.sub(r"[ \ue620]*\ue620[ \ue620]*", GAP, out)
    rows = [re.sub(r"^[;,]\s*", "", r.strip(" \ue620")) for r in out.split("\n")]
    return "\n".join(r for r in rows if r)
