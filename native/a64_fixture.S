// Synthetic ARM64 guest; no Alex Kidd assets or code.
.text
.globl guest_start
guest_start:
    stp x29, x30, [sp, #-16]!
    mov x29, sp
    mrs x1, tpidr_el0
    ldr x1, [x1]
    cbz x0, zero
    bl guest_add
    bl host_gate
    b done
zero:
    mov x0, x1
done:
    ldp x29, x30, [sp], #16
    ret
guest_add:
    add x0, x0, x1
    ret
.org 0x100
host_gate: // intercepted at guest address 0x1100; deliberately not executable.
    .word 0
