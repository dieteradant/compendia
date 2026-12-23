"""MediaWiki markup -> compact reader format.

Body control bytes: 0x0A end of paragraph; at paragraph start 0x01 heading, 0x02 subheading,
0x03 bullet, 0x08 indented; inline 0x04 + u24 link target ... 0x05, 0x06/0x07 bold on/off.
"""
import re, html
from glyphs import encode

LO, LM, LC, BO, BC = "\ue000", "\ue001", "\ue002", "\ue003", "\ue004"
I = re.I | re.S
RE_COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.S)
RE_REFSELF = re.compile(r"<ref\b[^<>]*/>", I)
RE_REF = re.compile(r"<ref\b[^>]*>.*?</ref\s*>", I)
RE_DROP = re.compile(r"<(gallery|timeline|score|imagemap|templatestyles|graph|mapframe|maplink|chem|ce|includeonly|references)\b[^>]*?(?:/>|>.*?</\1\s*>)", I)
RE_MATH = re.compile(r"<math\b[^>]*>.*?</math\s*>", I)
RE_BR = re.compile(r"<br\b[^>]*>", re.I)
RE_SUP = re.compile(r"<sup\b[^>]*>([^<]{0,12})</sup>", re.I)
RE_SUB = re.compile(r"<sub\b[^>]*>([0-9]{1,4})</sub>", re.I)
RE_TAG = re.compile(r"</?[a-zA-Z][^<>]{0,400}>")
RE_TPL = re.compile(r"\{\{((?:[^{}]|\{(?!\{)|\}(?!\}))*)\}\}")
RE_ARG = re.compile(r"\{\{\{[^{}]*\}\}\}")
RE_LINK = re.compile(r"\[\[((?:[^\[\]]|\[(?!\[)[^\[\]]*\])*)\]\]([a-z]*)")
RE_EXT = re.compile(r"\[(?:https?:|ftp:|mailto:)?//[^\s\]]+\s*([^\]]*)\]")
RE_MAGIC = re.compile(r"__[A-Z]+__")
RE_HEAD = re.compile(r"^(={1,6})\s*(.*?)\s*=*\s*$")
RE_EMPTYPAR = re.compile(r"\s*\([,;:.\s–—-]*\)")
RE_PARLEAD = re.compile(r"\(\s*[;,:]\s*")
RE_PARTAIL = re.compile(r"\s*[;,:]\s*\)")
RE_SP = re.compile(r"[ \t\u00a0]{2,}")
RE_SPP = re.compile(r" +([,.;:!?)])(?=\s|$)")
SUP = {"0": "⁰", "1": "¹", "2": "²", "3": "³", "4": "⁴", "n": "ⁿ"}
SUBD = str.maketrans("01234", "₀₁₂₃₄")
SKIP = {"references", "other websites", "notes", "further reading", "sources", "external links", "bibliography",
        "citations", "footnotes", "other web sites", "reference", "notes and references", "references and notes", "more reading", "gallery"}
NS = ("file:", "image:", "category:", "media:", "special:", "template:", "wikipedia:", "wp:", "help:", "user:", "portal:")
FIRST = {"nowrap", "small", "big", "nobr", "nowiki", "larger", "smaller", "center", "strong", "em", "midsize", "resize", "vanchor", "visible anchor",
         "unbulleted list", "plainlist", "abbr", "tooltip", "sc", "smallcaps", "italics correction", "nihongo", "math", "mvar", "var", "bold", "keypress", "ship", "u", "uss", "hms"}
LAST = {"lang", "transl", "transliteration", "color", "font color", "colored link", "script", "langnf"}

def split_args(s):
    if "[[" not in s: return s.split("|")
    out, d, cur = [], 0, []
    for t in re.split(r"(\[\[|\]\]|\|)", s):
        if t == "[[": d += 1
        elif t == "]]": d = max(0, d - 1)
        elif t == "|" and not d: out.append("".join(cur)); cur = []; continue
        cur.append(t)
    out.append("".join(cur)); return out

def template(m):
    a = split_args(m.group(1)); n = a[0].strip().lower().replace("_", " ")
    pos = [x.strip() for x in a[1:] if not re.match(r"\s*[\w -]+\s*=", x)]
    if not n: return ""
    if n in FIRST:
        if n in ("uss", "hms") and pos: return f"{n.upper()} {pos[0]}"
        return pos[0] if pos else ""
    if n in LAST: return pos[-1] if pos else ""
    if n.startswith("lang-"): return pos[0] if pos else ""
    if n in ("convert", "cvt") and len(pos) >= 2:
        if len(pos) > 3 and pos[1] in ("to", "-", "–", "and", "x", "by"): return f"{pos[0]} {pos[1]} {pos[2]} {pos[3]}"
        return f"{pos[0]} {pos[1]}"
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
def cell(c):
    c = RE_CELLATTR.sub("", c, 1).strip(" \t|")
    if RE_ATTRONLY.fullmatch(c): return ""
    return RE_SP.sub(" ", c)
RE_ATTRONLY = re.compile(r"(?:[\w-]+\s*=\s*(?:\"[^\"]*\"|[\w#%.;:-]+)\s*)+")
RE_STRAY = re.compile(r"\s*\|+\s*")

def tables(lines):
    """Turn {| ... |} tables into one bullet per row."""
    depth, row = 0, []
    def out():
        cs = [x for x in (cell(r) for r in row) if x]; row.clear()
        return ["*" + " · ".join(cs)] if cs else []
    for l in lines:
        s = l.strip()
        if s.startswith("{|") or (s.startswith(":") and s.lstrip(": ").startswith("{|")):
            if depth: yield from out()
            depth += 1; continue
        if not depth: yield l; continue
        if s.startswith("|}"): yield from out(); depth -= 1; rest = s[2:]; 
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
    s = RE_MATH.sub("[formula]", s)
    s = RE_ARG.sub("", s)
    for _ in range(14):
        s, k = RE_TPL.subn(template, s)
        if not k: break
    s = RE_BR.sub(" ", s)
    s = RE_SUP.sub(lambda m: "".join(SUP.get(c, c) for c in m[1]) if all(c in SUP for c in m[1]) else ("" if m[1].startswith("[") else (m[1] if m[1].isalpha() else "^" + m[1])), s)
    s = RE_SUB.sub(lambda m: m[1].translate(SUBD), s)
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
    s = RE_TAG.sub("", s); s = html.unescape(s); s = RE_MAGIC.sub("", s)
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

def tidy(s):
    """Same clean-up, but on the characters the disc font really has."""
    keep = "".join(c for c in s if c in KEEP or encode(c))
    keep = RE_SP.sub(" ", RE_EMPTYPAR.sub("", keep)); keep = RE_PARLEAD.sub("(", keep); keep = RE_PARTAIL.sub(")", keep)
    keep = RE_PAROPEN.sub("(", keep); return RE_SPP.sub(r"\1", keep).strip()
KEEP = {LO, LM, LC, BO, BC}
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
        paras.append((k, s))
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
