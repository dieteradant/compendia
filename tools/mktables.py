"""Write the glyph list for mkfont and the lookup tables for the reader. usage: mktables.py glyphs.txt tables.h"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import glyphs
open(sys.argv[1], "w").write("\n".join(str(ord(c)) if c else "0" for c in glyphs.GLYPHS))
open(sys.argv[2], "w").write(
    "static const short sin_tab[256] = {" + ",".join(str(round(4096 * math.sin(i * math.pi / 128))) for i in range(256)) + "};\n"
    "static const unsigned char fold_tab[] = {" + ",".join(map(str, glyphs.FOLD)) + "};\n")
