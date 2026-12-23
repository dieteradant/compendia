"""Character set shared by the converter and the font builder.

Encoding: 0x20-0x7E ASCII, 0x80-0xEF common characters (one byte),
0xF0-0xF3 + byte for the rest. Glyph index = byte - 0x20 for one-byte codes,
0xD0 + (lead - 0xF0) * 256 + byte for two-byte codes.
"""
import unicodedata

def _r(a, b): return [chr(c) for c in range(a, b + 1)]

ONE = list("éèêëáàâäãåæçíìîïñóòôöõøœúùûüýßÉÈÁÀÂÄÅÇÍÎÑÓÔÖØÚÜŠšŽžČčćĆłŁńśşŞğıİāēīōūŌĀřěůőűąężźŻđĐ–—‘’“”„…•°±²³×÷€£¥§©®™½¼¾−→←′″·«»¿¡")
ONE = list(dict.fromkeys(ONE))[:112]
TWO = [c for c in dict.fromkeys(
    _r(0xA1, 0xFF) + _r(0x100, 0x17F) + list("ƒơƠưƯǎǍșȘțȚəʻʼ") +
    _r(0x386, 0x3CE) + _r(0x400, 0x45F) + list("Ґґ") +
    list("†‡‰‹›⁄₂₃₁₀₄⁴ⁿℓ№Ω∂∆∏∑√∞∫≈≠≤≥◊ẀẁẂẃẄẅỲỳ⅓⅔⅛⅜⅝⅞"))
    if c not in ONE and c != "\xad"]

CODE = {chr(c): bytes([c]) for c in range(0x20, 0x7F)}
for i, c in enumerate(ONE): CODE[c] = bytes([0x80 + i])
for i, c in enumerate(TWO): CODE[c] = bytes([0xF0 + (i >> 8), i & 255])

# glyph index -> character (None = unused slot)
GLYPHS = [None] * (0xD0 + len(TWO))
for c in range(0x20, 0x7F): GLYPHS[c - 0x20] = chr(c)
for i, c in enumerate(ONE): GLYPHS[0x60 + i] = c
for i, c in enumerate(TWO): GLYPHS[0xD0 + i] = c

SUBST = {"\u00a0": " ", "\u2009": " ", "\u202f": " ", "\u2002": " ", "\u2003": " ", "\u200a": " ",
         "\u3000": " ", "\u2010": "-", "\u2011": "-", "\u2012": "–", "\u2015": "—", "\u2032": "′",
         "‚": ",", "‛": "'", "ʹ": "'", "ʾ": "'", "ʿ": "'", "`": "'", "\u200b": "", "\u200e": "", "\u200f": "",
         "\u00ad": "", "\ufeff": "", "\u2060": "", "♯": "#", "♭": "b", "⁻": "-", "₋": "-", "⁺": "+", "∙": "·",
         "⋅": "·", "●": "•", "■": "•", "▪": "•", "★": "*", "☆": "*", "∼": "~", "〜": "~", "↔": "–", "⟨": "<", "⟩": ">",
         "\t": " ", "ɑ": "a", "ʔ": "'", "ł": "ł"}
_cache = {}

def _enc1(c):
    if c in CODE: return CODE[c]
    if c in SUBST: return b"".join(CODE.get(x, b"") for x in SUBST[c])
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

_SPECIAL = {"ß": "S", "æ": "A", "œ": "O", "ø": "O", "đ": "D", "ð": "D", "ł": "L", "þ": "T", "ı": "I", "ħ": "H", "ŋ": "N", "ə": "E", "ĸ": "K", "ŧ": "T", "ſ": "S", "ƒ": "F"}
_GREEK = dict(zip("αβγδεζηθικλμνξοπρσςτυφχψω", "ABGDEZHTIKLMNXOPRSSTUFCPO"))
_CYR = dict(zip("абвгдежзийклмнопрстуфхцчшщъыьэюяґђєѕіїјљњћќўџ", "ABVGDEZZIIKLMNOPRSTUFHCCSS'Y'EUAGDEZIIJLNCKUD"))

def fold(c):
    """One sort byte per glyph: A-Z, 0-9, space, or 0 to ignore the character."""
    if c is None: return 0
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
