/* sphereBee: the variant's code, embedded as bytes and never read as source (build.sh copies the one file of the
   task to <output>/code.txt and assembles this file from <output>). sb_code to sb_code_end: those bytes, unchanged. */
    .section .rodata
    .globl sb_code
    .globl sb_code_end
    .balign 16
sb_code:
    .incbin "code.txt"
sb_code_end:
    .byte 0
    .section .note.GNU-stack,"",@progbits
