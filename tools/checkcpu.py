"""Fail if the program uses instructions or timing the PS1's R3000 lacks. usage: checkcpu.py main.elf objdump"""
import subprocess, sys, re
OK = set("add addi addiu addu and andi b bal beq beqz bgez bgezal bgtz blez bltz bltzal bne bnez break div divu j jal jalr jr lb lbu lh lhu li lui lw lwl lwr mfc0 mfhi mflo move mtc0 mthi mtlo mult multu neg negu nop nor not or ori sb sh sll sllv slt slti sltiu sltu sra srav srl srlv sub subu sw swl swr syscall xor xori".split())
rows = []
for l in subprocess.run([sys.argv[2], "-d", "--no-show-raw-insn", "-z", "-j", ".text", sys.argv[1]], capture_output=True, text=True).stdout.splitlines():
    m = re.match(r"\s*([0-9a-f]+):\s+(\S+)\s*(.*)", l)
    if m and m[2] != '<unknown>': rows.append((m[1], m[2], re.sub(r"<.*", "", m[3])))
bad = [r for r in rows if r[1] not in OK]
haz = []
for i, (a, op, args) in enumerate(rows[:-1]):
    if op in ("lw", "lb", "lbu", "lh", "lhu", "mfc0"):          # result is not ready for the very next instruction
        reg = args.split(",")[0]; n = rows[i + 1]; r = re.findall(r"\$\w+", n[2])
        src = r if n[1] in ("sw", "sb", "sh", "beq", "bne", "beqz", "bnez", "blez", "bgtz", "bltz", "bgez", "jr", "mult", "multu", "div", "divu", "mtc0", "mtlo", "mthi", "swl", "swr") else r[1:]
        if reg in src: haz.append((a, op, args, n[1:]))
    if op in ("mfhi", "mflo") and any(x[1] in ("mult", "multu", "div", "divu") for x in rows[i+1:i+3]): haz.append((a, op, "mult/div too soon"))
print(f"{len(rows)} instructions, {len(bad)} not on this CPU, {len(haz)} timing hazards")
for x in bad[:8] + haz[:8]: print("  ", x)
sys.exit(bool(bad or haz))
