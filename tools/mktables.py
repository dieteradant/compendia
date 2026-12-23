"""Write the glyph list for mkfont and the lookup tables for the reader. usage: mktables.py glyphs.txt tables.h"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glyphs
open(sys.argv[1], "w").write("\n".join("0" if not c else str(ord(c)) if c not in glyphs.SMALL_OF else
    glyphs.SMALL_OF[c][0] + str(ord(glyphs.SMALL_OF[c][1].replace("-", "−"))) for c in glyphs.GLYPHS))
open(sys.argv[2], "w").write(
    "static const short sin_tab[256] = {" + ",".join(str(round(4096 * math.sin(i * math.pi / 128))) for i in range(256)) + "};\n"
    "static const unsigned char fold_tab[] = {" + ",".join(map(str, glyphs.FOLD)) + "};\n")
