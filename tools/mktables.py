"""Write the glyph list for mkfont and the lookup tables for the reader. usage: mktables.py glyphs.txt tables.h"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glyphs
bars = {v: k for k, v in glyphs.BARS.items()}; marked = {v: k for k, v in glyphs.MARKED.items()}
def line(c):
    """What mkfont should draw: a code point, ^ or _ and a code point, =length of an overbar, or letter+accent."""
    if not c: return "0"
    if c in glyphs.SMALL_OF: k, b = glyphs.SMALL_OF[c]; return k + str(ord(b.replace("-", "−")))
    if c in bars: return f"={bars[c]}"
    if c in marked: return f"{ord(marked[c][0])}+{ord(marked[c][1])}"
    return str(ord(c))
open(sys.argv[1], "w").write("\n".join(map(line, glyphs.GLYPHS)))
open(sys.argv[2], "w").write(
    "static const short sin_tab[256] = {" + ",".join(str(round(4096 * math.sin(i * math.pi / 128))) for i in range(256)) + "};\n"
    "static const unsigned char fold_tab[] = {" + ",".join(map(str, glyphs.FOLD)) + "};\n")
