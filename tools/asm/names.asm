; Default names in English. The compiler copied each Japanese literal with instructions sized to it, so longer names need
; their own tables: 20 bytes an entry, eight two-byte letters and a NUL. tools/names.py writes names.inc and runs this.
.psx
.open "SLPS_029.44", 0x80137800

NAMESTRIDE equ 20
NICKFRAME equ 0xc8                      ; new part of op 15's stack frame, above the old one: five entries

; --- op that resets the name slots at 801b3cb8 (v0): family, given, two lengths, then ten names twice ---
.org 0x8015f39c
.area 0x8015f734-.
    la      t0, name_table
    move    t1, v0
    jal     copy_words                  ; ra is saved by the function
    li      t2, 2*NAMESTRIDE/4
    addiu   t1, v0, 0x2a
    jal     copy_bytes
    li      t2, 10*NAMESTRIDE
    la      t0, name_table + 2*NAMESTRIDE
    addiu   t1, v0, 0xf2
    jal     copy_bytes
    li      t2, 10*NAMESTRIDE
    b       0x8015f734
    nop
copy_words:
    lw      t3, 0(t0)
    addiu   t0, t0, 4
    addiu   t2, t2, -1
    sw      t3, 0(t1)
    bnez    t2, copy_words
    addiu   t1, t1, 4
    jr      ra
    nop
copy_bytes:
    lbu     t3, 0(t0)
    addiu   t0, t0, 1
    addiu   t2, t2, -1
    sb      t3, 0(t1)
    bnez    t2, copy_bytes
    addiu   t1, t1, 1
    jr      ra
    nop
    .align 4
.include "names.inc"
.endarea
.org 0x8015f734
    li      v1, FAMILY_LETTERS
.org 0x8015f73c
    li      v1, GIVEN_LETTERS

; --- op 15: Chiru and the four nicknames on the stack, read a letter at a time when a save is converted ---
.org 0x8015e3f4
    addiu   sp, sp, -(NICKFRAME + 5*NAMESTRIDE + 4)
.org 0x80164000
    addiu   sp, sp, NICKFRAME + 5*NAMESTRIDE + 4
.org 0x8015e428
.area 0x8015e560-.
    la      t0, nick_table
    addiu   t1, sp, NICKFRAME
    li      t2, 5*NAMESTRIDE/4
@@loop:
    lw      t3, 0(t0)
    addiu   t0, t0, 4
    addiu   t2, t2, -1
    sw      t3, 0(t1)
    bnez    t2, @@loop
    addiu   t1, t1, 4
    b       0x8015e560
    nop
clamp_speaker_len:                      ; op 0x30/0x1d: scripts index a 9-entry (0..8) speaker-width table with (v1-2)/2
    sltiu   v0, v1, 19
    bnez    v0, @@ok
    nop
    li      v1, 18
@@ok:
    sh      v1, 0(s0)
    lw      v0, 0x5c(s7)
    j       0x8015da40
    addiu   v0, v0, 3
.endarea
.org 0x80161854
    lhu     a2, NICKFRAME(v0)
.org 0x801619ec
    lh      a2, NICKFRAME + 1*NAMESTRIDE(v0)
.org 0x80161a08
    lh      a2, NICKFRAME + 2*NAMESTRIDE(v0)
.org 0x80161a24
    lh      a2, NICKFRAME + 3*NAMESTRIDE(v0)
.org 0x80161a40
    lh      a2, NICKFRAME + 4*NAMESTRIDE(v0)

; --- the same op: default names for a converted save whose player left theirs empty (a1 = target) ---
.org 0x80163f50
    la      t7, name_table + 10*NAMESTRIDE   ; Prill
    b       copy_default
    nop
.org 0x80163f7c
    la      t7, name_table + 4*NAMESTRIDE    ; Akiyama
    b       copy_default
    nop
.org 0x80163fa0
    la      t7, name_table + 5*NAMESTRIDE    ; Keisuke
copy_default:
    lb      t5, 0(t7)
    addiu   t7, t7, 1
    sb      t5, 0(a1)
    bnez    t5, copy_default
    addiu   a1, a1, 1
    nop

; --- ^N02 and its length: pointers to the nicknames ---
.macro nick_hi, at, reg, n
.org at
    lui     reg, hi(nick_table + (n)*NAMESTRIDE)
.endmacro
.macro nick_lo, at, reg, n
.org at
    addiu   reg, reg, lo(nick_table + (n)*NAMESTRIDE)
.endmacro
    nick_hi 0x8015b368, v0, 1
    nick_lo 0x8015b36c, v0, 1
    nick_hi 0x8015b330, v0, 2                ; delay slot of the branch to 8015b378
    nick_lo 0x8015b37c, v0, 2
    nick_hi 0x8015b38c, v0, 3
    nick_lo 0x8015b390, v0, 3
    nick_hi 0x8015b3a0, v0, 4
    nick_lo 0x8015b3a4, v0, 4
    nick_hi 0x8015d3d4, a0, 1
    nick_lo 0x8015d3dc, a0, 1
    nick_hi 0x8015d378, a0, 2                ; delay slot of the branch to 8015d3ec
    nick_lo 0x8015d41c, a0, 2
    nick_hi 0x8015d454, a0, 3
    nick_lo 0x8015d45c, a0, 3
    nick_hi 0x8015d490, a0, 4
    nick_lo 0x8015d498, a0, 4

; --- op 0x30 sub 0x0b modes 2 and 3: zero-extend 16-bit string table offsets (>= 0x8000) ---
.org 0x801595e4
    lhu     v0, 0(v0)
.org 0x80159638
    lhu     v0, 0(v0)

; --- op 0x30 sub 0x1d: clamp speaker length index <= 18 so names > 8 chars never read past the 0..8 table ---
.org 0x8015d580
    j       clamp_speaker_len
    nop
.close
