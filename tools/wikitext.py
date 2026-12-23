"""MediaWiki markup -> compact reader format.

Body control bytes: 0x0A end of paragraph; at paragraph start 0x01 heading, 0x02 subheading,
0x03 bullet, 0x08 indented; inline 0x04 + u24 link target ... 0x05, 0x06/0x07 bold on/off.
"""
import re, html
from glyphs import encode, protect, SUP, SUB
import texmath

LO, LM, LC, BO, BC = "\ue000", "\ue001", "\ue002", "\ue003", "\ue004"
NL, NP = "\ue005", "\ue006"                # a formula on a line of its own starts; ordinary text goes on
I = re.I | re.S
RE_COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.S)
RE_REFSELF = re.compile(r"<ref\b[^<>]*/>", I)
RE_REF = re.compile(r"<ref\b[^>]*>.*?</ref\s*>", I)
RE_DROP = re.compile(r"<(gallery|timeline|score|imagemap|templatestyles|graph|mapframe|maplink|includeonly|references)\b[^>]*?(?:/>|>.*?</\1\s*>)", I)
RE_MATH = re.compile(r"<math\b([^>]*)>(.*?)</math\s*>", I)
RE_QMATH = re.compile(r"<blockquote\b[^>]*>\s*((?:<math\b[^>]*>(?:(?!</math).)*</math\s*>[\s.,;]*)+)</blockquote\s*>", I)
RE_BLOCK = re.compile(r"display\s*=\s*[\"']?block", re.I)
RE_GLUED = re.compile(r"([a-z]{3})(<math\b)|(</math\s*>)([A-Za-z][a-z]{2})")
RE_BR = re.compile(r"<br\b[^>]*>", re.I)
RE_CHEM = re.compile(r"<(chem|ce)\b[^>]*>(.*?)</\1\s*>", I)
RE_SCRIPT = re.compile(r"<(su[pb])\b[^<>]*(?<!/)>((?:(?!</?su[pb]\b).)*)</\1\s*>", I)
RE_ORD = re.compile(r"(?:st|nd|rd|th|TH|ST|ND|RD)\b")
RE_PAGEREF = re.compile(r"(?i::?\s*(?:pp?|ch|chap|chapter|article|vol|fig)[.:]?\s*\d.*)|:\s*\d.*|\[.*", re.S)      # what is left of a footnote
RE_TAG = re.compile(r"</?[a-zA-Z][^<>]{0,400}>")
RE_TPL = re.compile(r"\{\{((?:[^{}]|\{(?!\{)|\}(?!\}))*)\}\}")
RE_ARG = re.compile(r"\{\{\{[^{}]*\}\}\}")
RE_LINK = re.compile(r"\[\[((?:[^\[\]]|\[(?!\[)[^\[\]]*\])*)\]\]([a-z]*)")
RE_EXT = re.compile(r"\[(?:https?:|ftp:|mailto:)?//[^\s\]]*\s*([^\]]*)\]")
RE_MAGIC = re.compile(r"__[A-Z]+__")
RE_HEAD = re.compile(r"^(={1,6})\s*(.*?)\s*=*\s*$")
RE_EMPTYPAR = re.compile(r"\s*\([,;:.\s–—-]*\)")
RE_PARLEAD = re.compile(r"\(\s*[;,:]\s*")
RE_PARTAIL = re.compile(r"\s*[;,:]\s*\)")
RE_SP = re.compile(r"[ \t\u00a0]{2,}")
RE_SPP = re.compile(r" +([,.;:!?)])(?=\s|$)")
SKIP = {"references", "other websites", "notes", "further reading", "sources", "external links", "bibliography",
        "citations", "footnotes", "other web sites", "reference", "notes and references", "references and notes", "more reading", "gallery"}
NS = ("file:", "image:", "category:", "media:", "special:", "template:", "wikipedia:", "wp:", "help:", "user:", "portal:")
FIRST = {"nowrap", "small", "big", "nobr", "nowiki", "larger", "smaller", "center", "strong", "em", "midsize", "resize", "vanchor", "visible anchor",
         "unbulleted list", "plainlist", "abbr", "tooltip", "sc", "smallcaps", "italics correction", "nihongo", "math", "mvar", "var", "bold", "keypress", "ship", "u", "uss", "hms", "subatomicparticle", "subatomic particle"}
LAST = {"lang", "transl", "transliteration", "color", "font color", "colored link", "script", "langnf"}

RE_LTOK = re.compile(f"({LO}\\d+{LM}|{LC}|{BO}|{BC})")
RE_QUOTES = re.compile(r"'{2,}")
def script(up, s):
    """Raise or lower text with the font's small characters. Other characters stay as they are."""
    s = html.unescape(RE_TAG.sub("", s)); s = RE_QUOTES.sub("", s).strip()
    text = RE_LTOK.sub("", s).strip()
    if up:
        if RE_PAGEREF.fullmatch(text): return ""
        if RE_ORD.fullmatch(text): return s
        if text.lower() == "tm": return "™"
    if len(text) > 30: return " " + s
    t = SUP if up else SUB
    return "".join(x if RE_LTOK.fullmatch(x) else "".join(t.get(c, c) for c in x) for x in RE_LTOK.split(s))

BOND = {"\\s": "-", "\\d": "=", "\\t": "≡", "\\q": "≣"}
RE_CHARGE = re.compile(r"\^\{([^{}]*)\}|\^(\d*[+-]?)|_\{([^{}]*)\}|_(\w)|\((\d*[+-])\)|(?<=[A-Za-z)\]])(\d+(?:\.\d+)?)|(?<=[A-Za-z0-9)\]])([+-])(?=$|[\s,;.)\]}])")
def formula(s):
    """Chemical formula as people type it (H2SO4, SO4(2-), Na+) -> small digits and charges."""
    for k, v in BOND.items(): s = s.replace(k, v)
    def one(t):
        def f(m):
            up = next((g for g in (m[1], m[2], m[5], m[7]) if g is not None), None)
            low = next((g for g in (m[3], m[4], m[6]) if g is not None), None)
            return script(True, up) if up is not None else script(False, low)
        return RE_CHARGE.sub(f, t).replace("<->", "↔").replace("->", "→")
    def link(m):
        t, bar, lab = m[1].partition("|"); return f"[[{t}|{one(lab if bar else t)}]]"
    return "".join(link(m) if (m := re.fullmatch(r"\[\[([^\[\]]*)\]\]", x)) else one(x) for x in re.split(r"(\[\[[^\[\]]*\]\])", s))
def maths(m):
    """TeX formula -> one-line text, safe from the wiki markup clean-up."""
    try: t = protect(texmath.convert(m[2])).replace("\n", NL)
    except texmath.Unknown: return "[formula]"
    return NL + t + NP if RE_BLOCK.search(m[1]) else t
def chem_args(pos):
    """{{chem|H|2|O}}: numbers are lowered, a number with a sign at the end is raised."""
    out = ""
    for i, x in enumerate(pos):
        if re.fullmatch(r"\d*[+\-−–]", x): out += script(True, x)
        elif re.fullmatch(r"[\d.,xyn+-]+", x) and i: out += script(False, x)
        else: out += x
    return out

def split_args(s):
    if "[[" not in s: return s.split("|")
    out, d, cur = [], 0, []
    for t in re.split(r"(\[\[|\]\]|\|)", s):
        if t == "[[": d += 1
        elif t == "]]": d = max(0, d - 1)
        elif t == "|" and not d: out.append("".join(cur)); cur = []; continue
        cur.append(t)
    out.append("".join(cur)); return out

MUSIC = {"flat": "♭", "b": "♭", "sharp": "♯", "#": "♯", "natural": "♮", "n": "♮", "doubleflat": "♭♭", "bb": "♭♭", "doublesharp": "×", "##": "×", "x": "×",
         "♭": "♭", "♯": "♯", "♮": "♮", "halfflat": " half-flat", "d": " half-flat", "halfsharp": " half-sharp", "t": " half-sharp",
         "db": " three-quarter-flat", "#t": " three-quarter-sharp", "dimslash": "ø", "cuttime": "2/2", "allabreve": "2/2", "commontime": "4/4",
         "crotchet": "crotchet", "quarter": "quarter note", "minim": "minim", "half": "half note", "quaver": "quaver", "eighth": "eighth note"}
def music(pos):
    """{{music|flat}}, {{music|time|3|4}}: accidentals and time signatures."""
    k = re.sub(r"[\s-]", "", pos[0].lower())
    return "/".join(pos[1:3]) if k == "time" else MUSIC.get(k, "")
def template(m):
    a = split_args(m.group(1)); n = a[0].strip().lower().replace("_", " ")
    pos = [re.sub(r"^\s*\d\s*=", "", x).strip() for x in a[1:] if not re.match(r"\s*(?!\d\s*=)[\w -]+\s*=", x)]
    if not n: return ""
    if n == "music" and pos: return music(pos)
    if n in ("flat", "sharp", "natural", "doubleflat", "doublesharp") and len(a) == 1: return MUSIC[n]
    if n == "time signature" and len(pos) > 1: return "/".join(pos[:2])
    if n in ("ordered list", "bulleted list", "hanging indent") and pos:
        c = "#" if n[0] == "o" else "*" if n[0] == "b" else ":"
        return "\n" + "\n".join(c + re.sub(r"\s*\n\s*", " ", x) for x in pos if x) + "\n"
    if n == "chem2": return formula(pos[0]) if pos else ""
    if n in ("chem", "chemical formula"): return chem_args(pos)
    if n in ("sup", "sub", "smallsup", "smallsub") and pos: return script(n.endswith("sup"), pos[-1])
    if n in ("su", "sup sub", "subsup"):
        kv = dict((k.strip(), v.strip()) for k, _, v in (x.partition("=") for x in a[1:] if "=" in x))
        if n == "subsup" and len(pos) > 2: kv = {"b": pos[1], "p": pos[2]}
        return (pos[0] if n == "subsup" and pos else "") + script(False, kv.get("b", "")) + script(True, kv.get("p", ""))
    if n == "e" and pos: return " × 10" + script(True, pos[0])
    if n in ("10^", "exp") and pos: return "10" + script(True, pos[0]) if len(pos) == 1 else pos[0] + script(True, pos[1])
    if n in ("nuclide", "simple nuclide", "nuclide2") and pos:
        el, num = pos[0], pos[1] if len(pos) > 1 else ""
        return script(True, num) + el
    if n in FIRST:
        if n in ("uss", "hms") and pos: return f"{n.upper()} {pos[0]}"
        return pos[0] if pos else ""
    if n in LAST: return pos[-1] if pos else ""
    if n.startswith("lang-"): return pos[0] if pos else ""
    if n in ("convert", "cvt") and len(pos) >= 2:
        if len(pos) > 3 and pos[1] in ("to", "-", "–", "and", "x", "by"): return f"{pos[0]} {pos[1]} {pos[2]} {pos[3]}"
        return f"{pos[0]} {pos[1]}"
    if n == "val" and pos and (e := next((x.split("=", 1)[1].strip() for x in a[1:] if re.match(r"\s*e\s*=", x)), "")): return f"{pos[0]} × 10" + script(True, e)
    if n in ("val", "formatnum", "num", "gaps", "nts", "sort", "sortname", "ntsh") and pos: return " ".join(pos[:2]) if n == "sortname" else pos[-1 if n == "sort" else 0]
    if n.startswith("formatnum:"): return n[10:]
    if n in ("circa", "c.", "ca", "c"): return "c. " + (pos[0] if pos else "")
    if n in ("birth date", "birth date and age", "death date", "death date and age", "start date", "end date", "bda", "dob", "film date") and len(pos) >= 1:
        return "-".join(pos[:3])
    if n in ("!", "pipe"): return "|"
    if n in ("=",): return "="
    if n in ("ndash", "–", "snd", "spaced ndash", "spnd"): return " – "
    if n in ("mdash", "—"): return "—"
    if n in ("spaces", "nbsp", "space"): return " "
    if n in ("frac", "fraction", "sfrac") and pos: return pos[0] if len(pos) == 1 else (f"{pos[0]}/{pos[1]}" if len(pos) == 2 else f"{pos[0]} {pos[1]}/{pos[2]}")
    if n in ("flag", "flagcountry", "flagu", "fb", "flagicon link") and pos: return f"[[{pos[0]}]]" if len(pos[0]) > 3 else pos[0]
    if n in ("quote", "blockquote", "cquote", "quotation", "quote box", "rquote"):
        q = next((x.split("=", 1)[1] for x in a[1:] if re.match(r"\s*(text|quote|1)\s*=", x)), pos[0] if pos else "")
        return "\n:" + q.strip().replace("\n", " ") + "\n"
    if n in ("main", "main article", "see also", "details", "further", "seealso") and pos:
        return "\n:See: " + ", ".join(f"[[{p}]]" for p in pos[:6]) + "\n"
    if n == "marriage" and pos: return pos[0]
    if n in ("flatlist", "hlist", "ubl"): return ", ".join(pos)
    return ""

def norm(t):
    t = t.split("#")[0].replace("_", " ").strip().lstrip(":")
    t = re.sub(r"\s+", " ", t)
    return t[:1].upper() + t[1:]

RE_CELLATTR = re.compile(r"^[^|\[\]]*?\b[\w-]+\s*=[^|]*\|(?!\|)")
RE_CELLSPAN = re.compile(r"""^(?:(?:rowspan|colspan|style|scope|bgcolor|align)\s*=\s*"[^"]*"\s*)+""", re.I)
def cell(c):
    for _ in range(3): c = RE_CELLATTR.sub("", c.lstrip(" \t|"), 1)
    c = RE_CELLSPAN.sub("", c.strip(" \t|"))
    if RE_ATTRONLY.fullmatch(c): return ""
    return RE_SP.sub(" ", c)
RE_ATTRONLY = re.compile(r"(?:[\w-]+\s*=\s*(?:\"[^\"]*\"|[\w#%.;:-]+)\s*)+")
RE_STRAY = re.compile(r"\s*\|+\s*")

RE_PARAM = re.compile(r"\|\s*[A-Za-z][\w -]*=(?![^|]*\|)")       # a line of a broken data box
RE_TABHEAD = re.compile(r"(={2,6})[^=].*[^=]\1")
def tables(lines):
    """Turn {| ... |} tables into one bullet per row."""
    depth, row, loose, prose = 0, [], False, False   # loose: rows whose "{|" line came from a template
    def out():
        cs = [x for x in (cell(r) for r in row) if x]; row.clear()
        return ["*" + " · ".join(cs)] if cs else []
    for l in lines:
        s = l.strip()
        if s.startswith("{|") or (s.startswith(":") and s.lstrip(": ").startswith("{|")):
            if depth or row: yield from out()
            depth += 1; loose = False; continue
        if not depth:
            if s.startswith("|") and not s.startswith("|}") and not RE_PARAM.match(s): loose = True
            elif loose and s.startswith("!"): pass
            elif s.count("||") > 2: s = "|" + s; loose = True
            else:
                if loose: yield from out(); loose = False
                if not s.startswith("|"): yield l
                continue
        if RE_TABHEAD.fullmatch(s): yield from out(); yield s; prose = True; continue   # a layout table, or one never closed
        if prose and s[:1] not in ("|", "!"): yield l; continue
        prose = False
        if s.startswith("|}"): yield from out(); depth -= 1
        elif s.startswith("|-"): yield from out()
        elif s.startswith("|+"):
            yield from out(); c = cell(s[2:]); 
            if c: yield BO + c + BC
        elif s.startswith("!"): row.extend(re.split(r"!!|\|\|", s[1:]))
        elif s.startswith("|"): row.extend(s[1:].split("||"))
        elif s and row: row[-1] += " " + s.lstrip("*#: ")
    yield from out()

def clean(s, resolve):
    s = RE_COMMENT.sub("", s)
    s = RE_REFSELF.sub("", s); s = RE_REF.sub("", s); s = RE_DROP.sub("", s)
    s = RE_CHEM.sub(lambda m: formula(m[2]), s)
    if "<math" in s:
        s = RE_QMATH.sub(f"{NL}\\1{NP}", s); s = RE_GLUED.sub(lambda m: f"{m[1] or m[3]} {m[2] or m[4]}", s)
        s = re.sub(f"{NP}\\s*([.,;:])", f"\\1{NP}", RE_MATH.sub(maths, s))
    s = RE_ARG.sub("", s)
    for _ in range(14):
        s, k = RE_TPL.subn(template, s)
        if not k: break
    s = RE_BR.sub(" ", s)
    def link(m):
        p = m.group(1).split("|"); t = p[0].strip(); tl = t.lower().lstrip(": ")
        if tl.startswith(NS): return (p[-1] if t.startswith(":") else "") + m[2]
        lab = p[-1].strip() if len(p) > 1 else t
        if len(p) > 1 and not lab: lab = re.sub(r"\s*\(.*?\)$", "", t)
        if LO in lab: return lab + m[2]
        if not lab: return m[2]
        lab += m[2]
        if re.match(r"^[a-z]{2,3}(-[a-z]+)?:\S", t): return "" if len(p) == 1 else lab
        i = resolve(norm(t))
        lab = lab.lstrip(":")
        return lab if i is None else f"{LO}{i}{LM}{lab}{LC}"
    for _ in range(5):
        s, k = RE_LINK.subn(link, s)
        if not k: break
    s = RE_EXT.sub(r"\1", s)
    for _ in range(3):
        s, k = RE_SCRIPT.subn(lambda m: script(m[1].lower() == "sup", m[2]), s)
        if not k: break
    s = RE_TAG.sub("", s)
    while (t := html.unescape(s)) != s: s = t
    s = RE_MAGIC.sub("", s)
    s = s.replace("[[", "").replace("]]", "")
    return s

RE_BI = re.compile(r"'{2,5}")
def inline(s):
    b = False
    def f(m):
        nonlocal b
        n = len(m.group())
        if n in (3, 5): b = not b; return BO if b else BC
        return "'" if n == 4 else ""
    s = RE_BI.sub(f, s)
    if b: s += BC
    s = s.replace(BO + BC, "").replace("{{", "").replace("}}", "").replace("{|", "").replace("|}", "")
    s = RE_EMPTYPAR.sub("", s); s = RE_PARLEAD.sub("(", s); s = RE_PARTAIL.sub(")", s)
    if "|" in s: s = RE_STRAY.sub(" · ", s).strip(" ·")
    s = s.replace("\u200e", "").replace("\u200f", "").replace("\u200b", "")
    return s.strip()

RE_TOK = re.compile(f"{LO}(\\d+){LM}|{LC}|{BO}|{BC}")
def emit(s, base, links):
    out = bytearray(); p = 0; inl = False
    for m in RE_TOK.finditer(s):
        out += encode(s[p:m.start()]); p = m.end(); t = s[m.start()]
        if t == LO:
            if inl: out.append(5)
            links.append(base + len(out) + 1); out += b"\x04" + int(m.group(1)).to_bytes(3, "little"); inl = True
        elif t == LC:
            if inl: out.append(5); inl = False
        else: out.append(6 if t == BO else 7)
    out += encode(s[p:].replace(LM, "").replace(LO, ""))
    if inl: out.append(5)
    return out

T_END, T_ANY = f"(?:{LC}|{BC})", f"(?:{LC}|{BC}|{BO}|{LO}\\d+{LM})"
RE_HOLLOW = re.compile(f"{LO}\\d+{LM}\\s*{LC}|{BO}\\s*{BC}")
RE_SPACE = re.compile(r"[^\S\n]")
RE_SPTOK = re.compile(f" ({T_ANY}+) +")
RE_SPEND = re.compile(f" +({T_END}+)(?=[,.;:!?)](?:\\s|$))")
RE_SEPS = re.compile(r"([,;])(?:\s*[,;])+(?=\s|\)|$)")
RE_LABEL = re.compile(r"\b(?:(?:in|In|or) )?[A-Z][A-Za-z]+(?: [A-Z][a-z]+)?: *(?=[,;)]|$)")
RE_BRACKETS = re.compile(r"(?:(?<=\s)|(?<=\()|^)\[\s*\](?=[\s,.;)]|$)")
RE_NOTHING = re.compile(r"(?:(?<=\s)|(?<=\()|^)(?:\"\s*\"|“\s*”|‘\s*’|/\s*/)(?=[\s,.;)]|$)")
def tidy(s):
    """Same clean-up, but on the characters the disc font really has."""
    s = RE_SPACE.sub(" ", s)
    keep = "".join(c for c in s if c in KEEP or encode(c))
    for _ in range(2): keep = RE_HOLLOW.sub("", keep)
    if keep != s:                            # a foreign script was dropped: also drop what introduced it
        keep = RE_LABEL.sub("", RE_NOTHING.sub("", keep))
        if " · " in keep: keep = " · ".join(x for x in keep.split(" · ") if x.strip(" ,;:.!?"))
    keep = RE_BRACKETS.sub("", keep)
    for _ in range(2):
        keep = RE_SPEND.sub(r"\1", RE_SPTOK.sub(r" \1", RE_SP.sub(" ", keep)))
        keep = RE_SEPS.sub(lambda m: ";" if ";" in m[0] else ",", keep)
        keep = RE_PARTAIL.sub(")", RE_PARLEAD.sub("(", RE_EMPTYPAR.sub("", keep)))
        keep = RE_PAROPEN.sub("(", keep)
    return RE_SPP.sub(r"\1", keep).strip()
KEEP = {LO, LM, LC, BO, BC, NL, NP}
RE_PAROPEN = re.compile(r"\( +")
RE_PLAIN = re.compile(f"{LO}\\d+{LM}|[{LO}-{BC}]")
def convert(src, resolve, limit=300_000):
    """Return (body bytes, offsets of u24 link targets)."""
    paras = []; skip = 0; num = 0
    for l in tables(clean(src, resolve).split("\n")):
        l = l.rstrip(); s = l.strip()
        if not s: num = 0; continue
        if s[0] == "=" and (m := RE_HEAD.match(s)) and m[2]:
            lv = len(m[1]); t = RE_PLAIN.sub("", tidy(inline(m[2])))
            if skip and lv > skip: continue
            skip = lv if t.lower().strip(" :") in SKIP else 0
            if not skip and t: paras.append((1 if lv <= 2 else 2, t))
            continue
        if skip: continue
        c = s[0]; k = 0
        if c in "*#:;":
            r = s.lstrip("*#:; ")
            if c == "#": num += 1; r = f"{num}. {r}"; k = 8
            elif c == ";": r = f"{BO}{r}{BC}"
            else: k = 3 if c == "*" else 8
            s = r
        s = tidy(inline(s))
        if not re.search(r"\w", RE_PLAIN.sub("", s)): continue
        if s[0] == "|" or (s[0] == "}" and len(s) < 4): continue
        if NL not in s: paras.append((k, s)); continue
        rows = re.split(f"([{NL}{NP}])", s)
        if any(r.count(LO) != r.count(LC) or r.count(BO) != r.count(BC) for r in rows): rows = [re.sub(f"[{NL}{NP}]", " ", s)]
        for i in range(0, len(rows), 2):
            if r := rows[i].strip(): paras.append((k if i == 0 else 8 if rows[i - 1] == NL else 0, r))
    out = bytearray(); links = []
    for i, (k, t) in enumerate(paras):
        if k in (1, 2):                      # drop headings with nothing under them
            nx = next((p[0] for p in paras[i + 1:i + 2]), 1)
            if nx == 1 or (nx == 2 and k == 2): continue
        if k: out.append(k)
        out += emit(t, len(out), links); out.append(10)
        if len(out) > limit:
            out += encode("[This article is longer than the disc reader can hold. The rest is on the website.]") + b"\n"; break
    return bytes(out), links
