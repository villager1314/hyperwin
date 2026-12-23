// ARM64 compatibility adapter. Preserve the existing dispatcher and all normal returns.
.text
.p2align 6
relay:
    stp x29,x30,[sp,#-64]!
    mov x29,sp
    stp x0,x1,[sp,#16]
    stp x2,x3,[sp,#32]
    str x15,[sp,#48]
    blr x15
    cmn w0,#2
    b.ne done
    ldp x9,x1,[sp,#16]
    mov w10,#3
    movk w10,#0xc400,lsl #16
    cmp x9,x10
    b.ne done
    cmn x1,#1
    b.eq done
    adr x10,rows
    mov x11,#0
lookup:
    ldr x12,[x10],#80
    cmp x12,x1
    b.eq found
    add x11,x11,#1
    cmp x11,#8
    b.lo lookup
    b done
found:
    cmp x11,#0
    b.eq done
    sub x11,x11,#1
    ldp x2,x3,[sp,#32]
    cbz x2,done
    tst x2,#3
    b.ne done
    adr x12,relay
    ldr w13,box_delta
    nop
    add x12,x12,x13
    add x12,x12,x11,lsl #7
    ldp x13,x14,[x12]
    orr x13,x13,x14
    cbnz x13,done
    stp x2,x3,[x12]
    dc cvac,x12
    dsb sy
    mov x0,x9
    ldr x2,physical
    mov x3,xzr
    ldr x15,[sp,#48]
    blr x15
done:
    ldp x29,x30,[sp],#64
    ret
.p2align 3
physical: .quad 0x52390000f00dcafe
box_delta: .word 0xabba1234
.p2align 6
ap:
    mrs x9,mpidr_el1
    and x10,x9,#0xffffff
    ubfx x11,x9,#32,#8
    orr x10,x10,x11,lsl #32
    adr x11,rows
    add x11,x11,#80
    mov x9,#0
search:
    ldr x12,[x11],#80
    cmp x12,x10
    b.eq arrived
    add x9,x9,#1
    cmp x9,#7
    b.lo search
    b invalid
arrived:
    adr x10,relay
    ldr w11,box_delta
    nop
    add x10,x10,x11
    add x10,x10,x9,lsl #7
    ldp x16,x0,[x10]
    cbz x16,invalid
    mov x11,#0x160
    movk x11,#0x3ef0,lsl #16
    movk x11,#1,lsl #32
    add w12,w9,#0xa1
    strb w12,[x11,x9]
    dsb sy
    br x16
invalid:
    wfe
    b invalid

// X16 saved by the baseline thunk. Leave NZCV untouched.
.balign 8
rows:
    .fill 80,8,0
send:
    stp x9,x10,[sp,#-48]!
    stp x11,x12,[sp,#16]
source:
    mov x9,x0
    str x9,[sp,#32]
    tbz x9,#40,direct
    mrs x10,mpidr_el1
    ubfx x11,x10,#32,#8
    and x10,x10,#0xffffff
    orr x10,x10,x11,lsl #32
    adr x11,rows
    mov x12,#8
nextrow:
    ldr x9,[x11]
    eor x9,x9,x10
    cbz x9,rowmatch
    add x11,x11,#80
    sub x12,x12,#1
    cbnz x12,nextrow
    b passthrough
rowmatch:
    ldr x9,[sp,#32]
    and x9,x9,#0xf000000
    add x11,x11,#8
emit:
    ldr x10,[x11],#8
    cbz x10,restore
    orr x10,x10,x9
    msr icc_sgi1r_el1,x10
    b emit
passthrough:
    ldr x9,[sp,#32]
direct:
    msr icc_sgi1r_el1,x9
restore:
    ldp x11,x12,[sp,#16]
    ldp x9,x10,[sp],#48
    b restore_return
restore_return:
timer13:
    stp x16,x17,[sp,#-16]!
    nop

    mrs x16,cntv_ctl_el0
    tbz x16,#0,resume11
    tbz x16,#1,resume11
    bic x16,x16,#2
    msr cntv_ctl_el0,x16
    isb
resume11:
    ldp x16,x17,[sp],#16
    b .
