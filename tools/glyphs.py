"""Character set shared by the converter and the font builder.

Encoding: 0x20-0x7E ASCII, 0x80-0xEF common characters (one byte),
0xF0-0xF3 + byte for the rest. Glyph index = byte - 0x20 for one-byte codes,
0xD0 + (lead - 0xF0) * 256 + byte for two-byte codes.
Small raised and lowered characters are private-use code points: see raised() and lowered().
"""
import unicodedata

def _r(a, b): return [chr(c) for c in range(a, b + 1)]

ONE = list("éèêëáàâäãåæçíìîïñóòôöõøœúùûüýßÉÈÁÀÂÄÅÇÍÎÑÓÔÖØÚÜŠšŽžČčćĆłŁńśşŞğıİāēīōūŌĀřěůőűąężźŻđĐ–—‘’“”„…•°±²³×÷€£¥§©®™½¼¾−′″·«»¿¡")
ONE = list(dict.fromkeys(ONE))[:112]
SMALL = "0123456789+-=()abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ,./*αβγδθλμνπσφω∞→…ℓΔΣτ≤≥<>≠ψεζηρκχξ[]:;|∈⊙×·′∂"
SUP = {c: chr(0xE100 + i) for i, c in enumerate(SMALL)}; SUP.update({"1": "¹", "2": "²", "3": "³"})
SUB = {c: chr(0xE200 + i) for i, c in enumerate(SMALL)}
for _t in (SUP, SUB): _t.update({"−": _t["-"], "–": _t["-"], "\u2011": _t["-"], "µ": _t["μ"], "∗": _t["*"], "ϕ": _t["φ"]})
# maths symbols, drawn from STIX Two Math
SYMBOLS = list("∈∉∋∇≡≢ℵℶℷ⌊⌋⌈⌉⟨⟩∮∬∭↑↓→←↔↦⇒⇐⇔⇌‖⊗⊕⊖⊙∃∄∀∨∧¬≃≅∼≁∪∩⊂⊄⊃⊆⊈⊇∅∖∘⊥⊤∥∤∠△□∝∴∵≫≪∓≲≳⊢⊨⊻≜≺≻≼≽◁▷⋊⋉⊔⊓≍≐ℏℝℕℤℚℂℙℍ↙↗⋆∐♯♭♮")
# Overbars: no width of their own, written before the character they cover; one glyph for each length in pixels.
BARS = {w: chr(0xE400 + w) for w in range(3, 23)}
# Letters with an accent that Unicode has no single character for.
MARKED = {b + m: chr(0xE500 + i) for i, (b, m) in enumerate(
    [(b, "\u20d7") for b in "abcdefgijknpqrstuvwxyzABCDEFGHJLMPSTω∇"] + [(b, "\u0302") for b in "123bdfkmnpqrtvxzHPXYθμψβσ"] +
    [(b, "\u0303") for b in "xyzkXN"] + [(b, "\u0307") for b in "mnqrvxyθNQV"] + [(b, "\u0308") for b in "rxyθ"])
    if unicodedata.normalize("NFC", b + m) not in ONE and len(unicodedata.normalize("NFC", b + m)) > 1 or m != "\u20d7"}
SMALL_OF = {v: ("^" if t is SUP else "_", k) for t in (SUP, SUB) for k, v in t.items() if k in SMALL}   # glyph -> kind, base character
TWO = [c for c in dict.fromkeys(
    _r(0xA1, 0xFF) + _r(0x100, 0x17F) + list("ƒơƠưƯșȘțȚʼ") +
    _r(0x386, 0x3CE) + _r(0x400, 0x45F) + list("Ґґ") +
    list("†‡‰‹›⁄ℓ№Ω∂∆∏∑√∞∫≈≠≤≥◊ẀẁẂẃẄẅỲỳ⅛⅜⅝⅞"))
    if c not in ONE and c != "\xad"] + [c for c in SMALL_OF if c not in ONE]
TWO += [c for c in SYMBOLS if c not in ONE and c not in TWO] + list(BARS.values()) + list(MARKED.values())

CODE = {chr(c): bytes([c]) for c in range(0x20, 0x7F)}
for i, c in enumerate(ONE): CODE[c] = bytes([0x80 + i])
for i, c in enumerate(TWO): CODE[c] = bytes([0xF0 + (i >> 8), i & 255])

assert len(TWO) <= 1024
# Formula text uses stand-ins for characters that mean something in wiki markup.
QUOTE = {c: chr(0xE600 + ord(c)) for c in " |{}[]=*#:;'<>&~_!-"}
def protect(s): return "".join(c if c == " " else QUOTE.get(c, c) for c in s)

# glyph index -> character (None = unused slot)
GLYPHS = [None] * (0xD0 + len(TWO))
for c in range(0x20, 0x7F): GLYPHS[c - 0x20] = chr(c)
for i, c in enumerate(ONE): GLYPHS[0x60 + i] = c
for i, c in enumerate(TWO): GLYPHS[0xD0 + i] = c

SUBST = {"\u00a0": " ", "\u2009": " ", "\u202f": " ", "\u2002": " ", "\u2003": " ", "\u200a": " ",
         "\u3000": " ", "\u2010": "-", "\u2011": "-", "\u2012": "–", "\u2015": "—", "\u2032": "′",
         "‚": ",", "‛": "'", "ʹ": "'", "ʾ": "'", "ʿ": "'", "`": "'", "\u200b": "", "\u200e": "", "\u200f": "",
         "\u00ad": "", "\ufeff": "", "\u2060": "", "♯": "#", "♭": "b", "∙": "·",
         "⋅": "·", "●": "•", "■": "•", "▪": "•", "★": "*", "☆": "*", "〜": "~", "⟶": "→", "⟵": "←", "⟹": "⇒", "⟺": "⇔", "≌": "≅", "ə": "e", "ʻ": "‘",
         "\U0001d12b": "♭♭", "\U0001d12a": "×", "\t": " ", "ɑ": "a", "ʔ": "'", "ł": "ł"}
_cache = {v: k.encode() for k, v in QUOTE.items()}
_BASE = {v: k[0] for k, v in MARKED.items()}

def _enc1(c):
    if c in CODE: return CODE[c]
    if c in SUBST: return b"".join(CODE.get(x, b"") for x in SUBST[c])
    kind, _, base = unicodedata.decomposition(c).partition("> ")     # Unicode's own small characters
    if kind in ("<super", "<sub") and " " not in base:
        s = (SUP if kind == "<super" else SUB).get(chr(int(base, 16)))
        if s: return CODE[s]
    d = unicodedata.normalize("NFKD", c)
    out = b"".join(CODE.get(x, b"") for x in d if not unicodedata.combining(x))
    return out

def encode(s):
    out = []
    for c in s:
        b = _cache.get(c)
        if b is None: b = _cache[c] = _enc1(c)
        out.append(b)
    return b"".join(out)

def cut(enc, n):
    """At most n bytes of encoded text, never half a two-byte character."""
    i = 0
    while i < len(enc) and i + (w := 2 if enc[i] >= 0xF0 else 1) <= n: i += w
    return enc[:i]

def _small(s, t):
    """Raise or lower a string; None if some character has no small form."""
    r = [t.get(c, " " if c == " " else None) for c in s]
    return None if None in r else "".join(r)
def raised(s): return _small(s, SUP)
def lowered(s): return _small(s, SUB)

_SPECIAL = {"ß": "S", "æ": "A", "œ": "O", "ø": "O", "đ": "D", "ð": "D", "ł": "L", "þ": "T", "ı": "I", "ħ": "H", "ŋ": "N", "ə": "E", "ĸ": "K", "ŧ": "T", "ſ": "S", "ƒ": "F"}
_GREEK = dict(zip("αβγδεζηθικλμνξοπρσςτυφχψω", "ABGDEZHTIKLMNXOPRSSTUFCPO"))
_CYR = dict(zip("абвгдежзийклмнопрстуфхцчшщъыьэюяґђєѕіїјљњћќўџ", "ABVGDEZZIIKLMNOPRSTUFHCCSS'Y'EUAGDEZIIJLNCKUD"))

def fold(c):
    """One sort byte per glyph: A-Z, 0-9, space, or 0 to ignore the character."""
    if c is None: return 0
    if c in SMALL_OF: c = SMALL_OF[c][1]
    c = _BASE.get(c, c)
    if c == "♭": return ord("B")             # people type Bb
    b = unicodedata.normalize("NFKD", c)[0]
    if b.isascii() and b.isalnum(): return ord(b.upper())
    l = c.lower()
    l0 = unicodedata.normalize("NFKD", l)[0]
    for t in (_SPECIAL, _GREEK, _CYR):
        for k in (l, l0):
            if k in t and t[k] != "'": return ord(t[k])
    if c in " -–—/_:": return 32
    return 0

FOLD = bytes(fold(c) for c in GLYPHS)

def fold_bytes(enc):
    out = bytearray(); i = 0; n = len(enc)
    while i < n:
        b = enc[i]; i += 1
        if b >= 0xF0: g = 0xD0 + ((b - 0xF0) << 8) + enc[i]; i += 1
        else: g = b - 0x20
        f = FOLD[g]
        if f == 32 and (not out or out[-1] == 32): continue
        if f: out.append(f)
    return bytes(out)
