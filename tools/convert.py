"""Build WIKI.TXT / WIKI.IDX / WIKI.KEY from extracted shards. usage: convert.py shards outdir"""
import sys, os, zlib, pickle, struct, multiprocessing as mp, bisect, time, array
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glyphs import encode, fold_bytes
import wikitext, topics
src, out = sys.argv[1], sys.argv[2]
UNIT, SEC, KEY = 64, 2048, 24

def load():
    global IDS, REDIR
    titles, redir = pickle.load(open(f"{src}/titles.pkl", "rb"))
    IDS = {t: i for i, t in enumerate(titles)}; REDIR = redir
    return titles, redir
def resolve(t):
    for _ in range(3):
        i = IDS.get(t)
        if i is not None: return i
        t = REDIR.get(t)
        if t is None: return None
        t = t[:1].upper() + t[1:]
    return None
def blob(title, rev, src_text, res):
    body, links = wikitext.convert(src_text, res)
    if not body: body = encode("This article has only pictures or data boxes, which this disc leaves out. Its web address is below.") + b"\n"
    t = encode(title)[:200]
    if t and t[-1] >= 0xF0: t = t[:-1]
    head = b"CMPA" + struct.pack("<IIBBH", len(body), rev, len(t), 0, len(links)) + t
    return head + body, [l + len(head) for l in links]
def work(path):
    r = []
    with open(path, "rb") as f:
        while h := f.read(4):
            for i, t, rev, tx in pickle.loads(zlib.decompress(f.read(int.from_bytes(h, "little")))):
                try: b, l = blob(t, rev, tx, resolve)
                except Exception as e: b, l = blob(t, rev, "This article could not be converted.", resolve); print("ERR", t, repr(e), flush=True)
                r.append((i, b, array.array("I", l).tobytes()))
    return zlib.compress(pickle.dumps(r), 1)

def main():
    t0 = time.time(); titles, redir = load(); n = len(titles)
    paths = sorted(f"{src}/{f}" for f in os.listdir(src) if f.endswith(".shard"))
    blobs, links = [None] * (n + 2), [None] * (n + 2)
    with mp.get_context("fork").Pool(8) as p:
        for z in p.imap_unordered(work, paths):
            for i, b, l in pickle.loads(zlib.decompress(z)): blobs[i] = b; links[i] = l
    for k, (t, s) in enumerate(((topics.TOPICS_TITLE, topics.TOPICS), (topics.ABOUT_TITLE, topics.about(n, len({(fold_bytes(encode(t)[:120]), resolve(t)) for t in redir if resolve(t) is not None and fold_bytes(encode(t)[:120]) not in (b'', fold_bytes(encode(titles[resolve(t)])[:120]))}))))):
        b, l = blob(t, 0, s, resolve); blobs[n + k] = b; links[n + k] = array.array("I", l).tobytes()
    off = array.array("I"); o = 0
    for b in blobs: off.append(o // UNIT); o += (len(b) + UNIT - 1) // UNIT * UNIT
    print(f"parsed {n} in {time.time()-t0:.0f}s, text {o/1e6:.0f} MB, biggest {max(map(len, blobs))}")
    with open(f"{out}/WIKI.TXT", "wb") as f:
        for i, b in enumerate(blobs):
            b = bytearray(b)
            for p in array.array("I", links[i]):
                b[p:p+3] = off[int.from_bytes(b[p:p+3], "little")].to_bytes(3, "little")
            f.write(b); f.write(bytes(-len(b) % UNIT))
    ents = []
    for t, i in IDS.items(): e = encode(t)[:120]; ents.append((fold_bytes(e), e, off[i]))
    for t in redir:
        i = resolve(t)
        if i is None: continue
        e = encode(t)[:120]; k = fold_bytes(e)
        if k == fold_bytes(encode(titles[i])[:120]): continue      # same key as its target: redundant
        ents.append((k, e, off[i] | 0x80000000))
    seen, uniq = set(), []                         # real titles first, then one alternative title per key and target
    for x in sorted((x for x in ents if x[0]), key=lambda x: (x[0], x[2] >> 31, x[1])):
        if (x[0], x[2] & 0x7FFFFFFF) not in seen: seen.add((x[0], x[2] & 0x7FFFFFFF)); uniq.append(x)
    ents = uniq
    blocks, keys, cur, size, first = [], [], [], 2, b""
    def close():
        o = 2 + 2 * len(cur); tab, data = [], b""
        for r in cur: tab.append(o + len(data)); data += r
        blocks.append((struct.pack(f"<H{len(tab)}H", len(cur), *tab) + data).ljust(SEC, b"\0")); keys.append(first[:KEY].ljust(KEY, b"\0"))
    for k, e, r in ents:
        if e[-1] >= 0xF0 and (len(e) < 2 or e[-2] < 0xF0): e = e[:-1]
        rec = struct.pack("<IB", r, len(e)) + e
        if size + 2 + len(rec) > SEC: close(); cur, size = [], 2
        if not cur: first = k
        cur.append(rec); size += 2 + len(rec)
    close()
    open(f"{out}/WIKI.IDX", "wb").write(b"".join(blocks))
    open(f"{out}/WIKI.KEY", "wb").write(struct.pack("<4s5I", b"CMPK", len(blocks), n, len(ents), off[n], off[n + 1]).ljust(32, b"\0") + b"".join(keys))
    print(f"{len(ents)} index entries in {len(blocks)} blocks, {time.time()-t0:.0f}s total")
if __name__ == "__main__": main()
