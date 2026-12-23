LLVM ?= /opt/homebrew/opt/llvm/bin
LLD ?= ld.lld
CF = --target=mipsel-none-elf -march=mips1 -mabi=32 -msoft-float -mno-abicalls -fno-pic -G0 -O2 -ffreestanding -fno-builtin -mllvm -mno-check-zero-division -Wall -Wextra -Wno-misleading-indentation -Wno-sign-compare -Ibuild
B = build
.PHONY: all disc check clean
all: $(B)/MAIN.EXE $(B)/mkdisc
$(B)/tables.h: tools/mktables.py tools/glyphs.py
	mkdir -p $(B)
	python3 tools/mktables.py $(B)/glyphs.txt $@
$(B)/mkfont: tools/mkfont.swift
	mkdir -p $(B)
	swiftc -O $< -o $@
$(B)/font.bin: $(B)/mkfont $(B)/tables.h $(wildcard fonts/*.ttf fonts/*.otf)
	$(B)/mkfont fonts $(B)/glyphs.txt $@
$(B)/%.o: src/%.c src/ps1.h $(B)/tables.h Makefile
	$(LLVM)/clang $(CF) -S $< -o $(B)/$*.raw.s
	python3 tools/fixasm.py $(B)/$*.raw.s $(B)/$*.s
	$(LLVM)/clang $(CF) -c $(B)/$*.s -o $@ -Wno-unused-command-line-argument
$(B)/start.o: src/start.s $(B)/font.bin
	$(LLVM)/clang $(CF) -c $< -o $@ -Wno-unused-command-line-argument
$(B)/main.elf: $(B)/start.o $(B)/main.o $(B)/ps1.o src/link.ld
	$(LLD) -T src/link.ld -Map=$(B)/main.map -o $@ $(filter %.o,$^)
$(B)/MAIN.EXE: $(B)/main.elf
	$(LLVM)/llvm-objcopy -O binary $< $(B)/main.bin
	python3 tools/mkexe.py $(B)/main.bin $@
$(B)/mkdisc: tools/mkdisc.c
	mkdir -p $(B)
	cc -O2 -o $@ $<
DATA ?= build/data
disc: all
	mkdir -p disc
	$(B)/mkdisc disc/compendia.bin disc/compendia.cue SYSTEM.CNF=src/SYSTEM.CNF MAIN.EXE=$(B)/MAIN.EXE WIKI.KEY=$(DATA)/WIKI.KEY WIKI.IDX=$(DATA)/WIKI.IDX WIKI.TXT=$(DATA)/WIKI.TXT

check: $(B)/main.elf
	python3 tools/checkcpu.py $< $(LLVM)/llvm-objdump

clean:
	rm -rf $(B)/*.o $(B)/*.s $(B)/main.* $(B)/MAIN.EXE $(B)/font.bin $(B)/tables.h $(B)/glyphs.txt $(B)/mkfont $(B)/mkdisc
