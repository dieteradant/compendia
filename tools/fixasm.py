"""R3000 rule: two instructions must separate mfhi/mflo from the next mult/div. LLVM does not know it, so pad."""
import sys, re
L = open(sys.argv[1]).read().split("\n"); out = []; n = 0
ins = lambda l: re.match(r"\s+([a-z]\w*)\s", l + " ")
for i, l in enumerate(L):
    out.append(l); m = ins(l)
    if m and m[1] in ("mfhi", "mflo"):
        gap = 0
        for k in L[i + 1:]:
            q = ins(k)
            if not q: continue
            if q[1] in ("mult", "multu", "div", "divu"): out += ["\tnop"] * (2 - gap); n += 1; break
            gap += 1
            if gap == 2: break
open(sys.argv[2], "w").write("\n".join(out)); print(f"{sys.argv[1]}: padded {n} places")
