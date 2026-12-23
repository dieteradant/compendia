"""Split a MediaWiki XML dump into shards of main-namespace pages.
usage: extract.py dump.xml.bz2 outdir [shards]"""
import sys, os, bz2, zlib, pickle, re, html
src, out = sys.argv[1], sys.argv[2]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 32
os.makedirs(out, exist_ok=True)
shards = [[] for _ in range(N)]; files = [open(f"{out}/{i:02d}.shard", "wb") for i in range(N)]
redir, titles = {}, []
T = re.compile(r"<title>(.*?)</title>"); R = re.compile(r'<redirect title="(.*?)" />')
REV = re.compile(r"<revision>\s*<id>(\d+)</id>"); TX = re.compile(r"<text[^>]*?(?<!/)>(.*?)</text>", re.S)
def flush(i):
    b = zlib.compress(pickle.dumps(shards[i]), 1); files[i].write(len(b).to_bytes(4, "little") + b); shards[i] = []
n = 0; buf = ""
dec = bz2.BZ2Decompressor(); import codecs; u8 = codecs.getincrementaldecoder("utf-8")()
def chunks():
    global dec
    with open(src, "rb") as f:
        while raw := f.read(1 << 20):
            while raw:
                yield u8.decode(dec.decompress(raw))
                raw = dec.unused_data if dec.eof else b""
                if dec.eof: dec = bz2.BZ2Decompressor()
for c in chunks():
    buf += c; pages = buf.split("</page>"); buf = pages.pop()
    for p in pages:
        if "<ns>0</ns>" not in p: continue
        t = html.unescape(T.search(p).group(1)); r = R.search(p)
        if r: redir[t] = html.unescape(r.group(1)).split("#")[0]; continue
        m = TX.search(p)
        if not m: continue
        s = n % N; shards[s].append((n, t, int(REV.search(p).group(1)), html.unescape(m.group(1)))); titles.append(t); n += 1
        if len(shards[s]) >= 256: flush(s)
for i in range(N): flush(i); files[i].close()
pickle.dump((titles, redir), open(f"{out}/titles.pkl", "wb"))
print(f"{n} articles, {len(redir)} redirects")
