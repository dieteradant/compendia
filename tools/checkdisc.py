"""Independent check of the image: EDC of sampled sectors, ISO tree, article lookups. usage: checkdisc.py image.bin"""
import sys, struct, random, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glyphs import GLYPHS
f = open(sys.argv[1], "rb"); n = os.path.getsize(sys.argv[1]) // 2352
def raw(l): f.seek(l * 2352); return f.read(2352)
def sec(l, c=1): return b"".join(raw(l + i)[24:2072] for i in range(c))
def edc(b):
    e = 0
    for x in b:
        e ^= x
        for _ in range(8): e = (e >> 1) ^ (0xD8018001 if e & 1 else 0)
    return e
bcd = lambda v: v // 10 * 16 + v % 10
for l in [16, 22, n - 1] + random.Random(1).sample(range(n), 60):
    s = raw(l); a = l + 150
    assert edc(s[16:2072]) == struct.unpack("<I", s[2072:2076])[0], l
    assert s[12:16] == bytes([bcd(a // 4500), bcd(a // 75 % 60), bcd(a % 75), 2]), l
root = sec(22); o = 0; files = {}
while root[o]:
    files[root[o+33:o+33+root[o+32]].decode("latin1")] = struct.unpack_from("<I", root, o+2)[0], struct.unpack_from("<I", root, o+10)[0]; o += root[o]
print(files)
def dec(b):
    out = []; i = 0
    while i < len(b):
        c = b[i]; i += 1
        if c == 4: i += 3; out.append("[")
        elif c == 5: out.append("]")
        elif c < 32: out.append({10: "\n", 1: "# ", 2: "## ", 3: "* "}.get(c, ""))
        elif c >= 0xF0: out.append(GLYPHS[0xD0 + (c - 0xF0) * 256 + b[i]]); i += 1
        else: out.append(GLYPHS[c - 32])
    return "".join(out)
T = files["WIKI.TXT;1"][0]
def art(ref):
    o = (ref & 0x7FFFFFFF) * 64; b = sec(T + o // 2048, 2)[o % 2048:]; m, ln, rev, tn, _, nl = struct.unpack_from("<4sIIBBH", b); assert m == b"CMPA", ref
    tot = 16 + tn + ln; b = sec(T + o // 2048, (o % 2048 + tot + 2047) // 2048)[o % 2048:][:tot]
    return dec(b[16:16+tn]), b[16+tn:], nl
def refs(b):
    i = 0; r = []
    while i < len(b):
        if b[i] == 4: r.append(int.from_bytes(b[i+1:i+4], "little")); i += 4
        elif b[i] >= 0xF0: i += 2
        else: i += 1
    return r
if __name__ == "__main__":
    I, sz = files["WIKI.IDX;1"]; R = random.Random(2); tot = 0
    for _ in range(300):
        b = sec(I + R.randrange(sz // 2048)); k = R.randrange(struct.unpack_from("<H", b)[0]); p = struct.unpack_from("<H", b, 2 + 2 * k)[0]
        ref, l = struct.unpack_from("<IB", b, p); t = dec(b[p+5:p+5+l]); at, body, nl = art(ref)
        if not ref >> 31: assert at == t, (at, t)
        rs = refs(body); assert len(rs) == nl
        for r in rs[:5]: art(r); tot += 1
    print("300 index entries and", tot, "links all lead to articles")
