"""Flat binary -> PS-EXE. usage: mkexe.py in.bin out.exe"""
import sys, struct
d = open(sys.argv[1], "rb").read(); d += bytes(-len(d) % 2048)
h = bytearray(2048); h[:8] = b"PS-X EXE"
struct.pack_into("<IIII", h, 0x10, 0x80010000, 0, 0x80010000, len(d)); struct.pack_into("<II", h, 0x30, 0x801FFFF0, 0)
open(sys.argv[2], "wb").write(h + d); print(f"MAIN.EXE {len(d)//1024} KB")
