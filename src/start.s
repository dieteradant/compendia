    .set noreorder
    .section .text.start,"ax",@progbits
    .globl _start
_start:
    lui   $sp, 0x801F
    ori   $sp, $sp, 0xFFF0
    li    $a0, 1            # EnterCriticalSection: interrupts off for good
    syscall
    nop
    mtc0  $zero, $12
    nop
    nop
    lui   $t0, %hi(__bss_start)
    addiu $t0, $t0, %lo(__bss_start)
    lui   $t1, %hi(__bss_end)
    addiu $t1, $t1, %lo(__bss_end)
1:  sw    $zero, 0($t0)
    addiu $t0, $t0, 4
    sltu  $t2, $t0, $t1
    bnez  $t2, 1b
    nop
    jal   main
    nop
2:  b     2b
    nop

    .section .rodata
    .globl font_data
    .balign 4
font_data:
    .incbin "font.bin"
    .balign 4
