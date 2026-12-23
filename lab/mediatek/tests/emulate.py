"""Offline R13 tests. Run from the module root with python -m tests.emulate."""

import struct, sys, zipfile
import pefile
from tools.firmware import symbols


def fixture():
    with zipfile.ZipFile("input/kernel.zip") as z:
        return pefile.PE(data=z.read("ntoskrnl.exe"), fast_load=True)


def run():
    p = fixture()
    d = p.get_memory_mapped_image()
    sy = symbols()

    import os

    alt = int(os.getenv("ALTERNATE", "0"))
    if alt:
        d = d[:0x4A6DF0] + struct.pack("<I", 0x94196494) + d[0x4A6DF4:]
    import unicorn as u
    import unicorn.arm64_const as arm

    P = 0x100000000
    V = 0xFFFF800001000000
    F = 0x1EA770000
    S = 0x84000000
    M = 0x13EF00100

    def q(n):
        return struct.pack("<Q", n)

    def w32(n):
        return struct.pack("<I", n)

    def tab(sig, n):
        t = bytearray(n)
        t[0:4] = sig
        t[4:8] = w32(n)
        return t

    def fix(t):
        t[9] = (-sum(t)) % 256
        return bytes(t)

    def emulator(n, ids=None, valid=True):
        e = u.Uc(u.UC_ARCH_ARM64, u.UC_MODE_ARM)
        e.mem_map(F, 0x20000)
        e.mem_write(F, pefile.PE("build/COMPAT.EFI").get_memory_mapped_image())
        e.mem_map(S, 0x100000)
        e.mem_map(M - 0x100, 4096)
        st = S + 4096
        bs = S + 8192
        cfg = S + 12288
        rs = S + 16384
        xs = S + 20480
        fa = S + 24576
        ma = S + 28672
        e.mem_write(st + 96, q(bs) + q(1) + q(cfg))
        e.mem_write(cfg, bytes.fromhex("71e86888f1e4d311bc220080c73c8881") + q(rs))
        t = bytearray(36)
        t[:8] = b"RSD PTR "
        t[15] = 2
        t[8] = (-sum(t)) % 256
        t[20] = 36
        t[24:32] = q(xs)
        t[32] = (-sum(t)) % 256
        e.mem_write(rs, bytes(t))
        t = tab(b"XSDT", 52)
        t[36:] = q(fa) + q(ma)
        e.mem_write(xs, fix(t))
        t = tab(b"FACP", 148)
        t[129] = 3
        e.mem_write(fa, fix(t))
        t = tab(b"APIC", 44 + 80 * n)
        for i in range(n):
            j = 44 + i * 80
            t[j] = 11
            t[j + 1] = 80
            t[j + 12] = 1
            t[j + 68 : j + 76] = q(ids[i] if ids else i)
        e.mem_write(ma, fix(t))
        exitptr = bs + 24 + 26 * 8
        e.mem_write(exitptr, q(S))
        e.reg_write(arm.UC_ARM64_REG_SP, S + 0xF0000)
        e.reg_write(arm.UC_ARM64_REG_X1, st)
        e.reg_write(arm.UC_ARM64_REG_LR, S + 16)
        e.emu_start(F + sy("entry"), F + 0x3BE4, count=50000)
        assert e.reg_read(arm.UC_ARM64_REG_PC) == F + 0x3BE4
        assert e.mem_read(exitptr, 8) == q(F + sy("finish") if valid and n >= 2 else S)
        return e

    emulator(2, [0, 0], False)
    emulator(2, [0, 16], False)
    emulator(2, [1, 2], False)
    for n in range(1, 9):
        e = emulator(n)
    e.mem_map(P, 0x1300000)
    e.mem_write(P, d)
    e.mem_write(M + 56, q(P))
    e.mem_write(M + 104, q(1) + q(0x5234))
    shift = int(os.getenv("SHIFT", "0"))
    if shift:
        # Synthetic layout only, not a second kernel. Move both storage locations.
        e.mem_write(
            P + p.OPTIONAL_HEADER.get_field_absolute_offset("SizeOfImage"),
            w32(0x124C000),
        )
        for section in p.sections:
            if section.Name.startswith(b".text"):
                e.mem_write(P + section.get_file_offset() + 8, w32(0x475AF0))
            if section.Name.startswith(b".data"):
                e.mem_write(P + section.get_file_offset() + 8, w32(0x207B88))
    t = 0x355498
    ts = 0x214994

    def jump(x, y):
        return w32(0x14000000 | (((y - x) // 4) & 0x3FFFFFF))

    e.mem_write(M + 120, q(ts) + q(t))
    # Run the R4 stub generator in the linked firmware. Skip cache maintenance only.
    resume = 0x214940
    for reg, val in [
        (0, P + t),
        (13, P + ts),
        (14, P + resume),
        (25, P),
        (10, 0xD51BE330),
    ]:
        e.reg_write(arm.UC_ARM64_REG_X0 + reg, val)
    for start, end in [(0x3A20, 0x3AFC), (0x3B00, 0x3B10)]:
        e.emu_start(F + start, F + end, count=160)
        assert e.reg_read(arm.UC_ARM64_REG_PC) == F + end
    print("R4 thunk", e.mem_read(P + t, 24).hex(), flush=True)
    assert e.mem_read(P + ts, 4) == jump(ts, t)
    assert e.mem_read(P + t + 20, 4) == jump(t + 20, resume)
    e.mem_write(S, bytes.fromhex("000080d2c0035fd6"))
    e.reg_write(arm.UC_ARM64_REG_LR, S + 16)
    e.emu_start(F + sy("finish"), S + 16, count=160000000)
    assert e.mem_read(M + 112, 8) == q(0x15213 + (alt << 24)), e.mem_read(M + 112, 8)
    assert e.mem_read(P + 0x4A6DF0, 4) == d[0x4A6DF0:0x4A6DF4]
    print("linked EFI: topology guard and real memory image passed")
    V = 0x300000000
    e.mem_map(V, 0x1300000)
    e.mem_write(V, bytes(e.mem_read(P, len(d))))
    site = 0x4A6DF4
    code = 0x675A00 + shift * 256
    box = 0xE07C80 - shift * 128
    assert e.mem_read(M + 152, 8) == q((box << 32) | code)
    print("slots", hex(code), hex(box))
    entry = P + code + 256
    calls = []
    results = []

    def hook(e, pc, size, user):
        if pc == S + 64:
            calls.append([e.reg_read(arm.UC_ARM64_REG_X0 + i) for i in range(4)])
            for i in range(1, 18):
                e.reg_write(arm.UC_ARM64_REG_X0 + i, 0)
            e.reg_write(arm.UC_ARM64_REG_X0, results.pop(0) & ((1 << 64) - 1))
            e.reg_write(arm.UC_ARM64_REG_PC, e.reg_read(arm.UC_ARM64_REG_LR))
        if pc == entry:
            e.reg_write(arm.UC_ARM64_REG_X9, 0x80000000 + core)
            e.reg_write(arm.UC_ARM64_REG_PC, pc + 4)

    e.hook_add(u.UC_HOOK_CODE, hook)

    def launch(core, rc, second=None):
        args = [0xC4000003, core, 0x81000000 + 4096 * core, 0xABCDE00000000000 + core]
        results[:] = [rc] + ([] if second is None else [second])
        calls.clear()
        for i, a in enumerate(args):
            e.reg_write(arm.UC_ARM64_REG_X0 + i, a)
        e.reg_write(arm.UC_ARM64_REG_X15, S + 64)
        e.emu_start(V + site, V + site + 4, count=300)
        assert (
            not results
            and calls[0] == args
            and e.reg_read(arm.UC_ARM64_REG_SP) == S + 0xF0000
        )
        assert e.reg_read(arm.UC_ARM64_REG_X0) == (
            (rc if second is None else second) & ((1 << 64) - 1)
        )
        if second is not None:
            assert calls[1] == [0xC4000003, core, entry, 0]
        return args

    for rc in [0, -1, -4, -5, -6]:
        launch(1, rc)
    for core in [0, 8]:
        launch(core, -2)
    e.mem_map(0x81000000, 0x10000)
    for core in range(1, 8):
        launch(core, -2, 0)
    e.mem_write(P + box, bytes(e.mem_read(V + box, 896)))
    for core in [5, 1, 4, 3, 7, 6, 2]:
        e.reg_write(arm.UC_ARM64_REG_X0, 0)
        dest = 0x81000000 + 4096 * core
        e.emu_start(entry, dest, count=150)
        assert (
            e.reg_read(arm.UC_ARM64_REG_PC) == dest
            and e.reg_read(arm.UC_ARM64_REG_X0) == 0xABCDE00000000000 + core
        )
    assert bytes(e.mem_read(M + 96, 8)) == bytes.fromhex("a1a2a3a4a5a6a700")
    launch(1, -2)
    print(
        "7 per-CPU slots, zero context retry, out-of-order APs, original results and repeat guard passed"
    )

    # Exercise the exported kernel's CPU_ON worker with simulated platform responses.
    def platform(cpu, pc, size, user):
        if pc == V + 0x62E120:
            cpu.reg_write(arm.UC_ARM64_REG_PC, cpu.reg_read(arm.UC_ARM64_REG_LR))
        if pc == V + 0x62D808:
            calls.append([cpu.reg_read(arm.UC_ARM64_REG_X0 + i) for i in range(4)])
            cpu.reg_write(arm.UC_ARM64_REG_X0, results.pop(0) & ((1 << 64) - 1))
            cpu.reg_write(arm.UC_ARM64_REG_PC, pc + 4)

    e.hook_add(u.UC_HOOK_CODE, platform)
    e.mem_write(S + 0x30048, q(V + 0x496990))
    e.mem_write(S + 0x30068, w32(1))
    for scenario in [[0], [-2, 0]]:
        e.mem_write(V + box, bytes(896))
        results[:] = scenario
        calls.clear()
        for i, a in enumerate([S + 0x30000, 1, 0x81001000, 0x12345678]):
            e.reg_write(arm.UC_ARM64_REG_X0 + i, a)
        e.reg_write(arm.UC_ARM64_REG_LR, S + 16)
        e.emu_start(V + 0x4A6DA0, S + 16, count=500)
        assert (
            e.reg_read(arm.UC_ARM64_REG_PC) == S + 16
            and not results
            and e.reg_read(arm.UC_ARM64_REG_X0) == 0
        )
        print("guest path", calls)
        assert calls[0] == [0xC4000003, 1, 0x81001000, 0x12345678] and len(
            calls
        ) == len(scenario)
        if len(scenario) == 2:
            assert calls[1] == [0xC4000003, 1, entry, 0]
    # Exercise the real linked guest path with modeled timer register access.
    for ctl in range(8):
        cpu = u.Uc(u.UC_ARCH_ARM64, u.UC_MODE_ARM)
        for base in [ts, t, code]:
            page = base & ~4095
            cpu.mem_map(page, 4096)
            cpu.mem_write(page, bytes(e.mem_read(P + page, 4096)))
        cpu.mem_map(S, 4096)
        cpu.reg_write(arm.UC_ARM64_REG_SP, S + 256)
        cpu.reg_write(arm.UC_ARM64_REG_X16, 0x1234)
        cpu.reg_write(arm.UC_ARM64_REG_X17, 0xABCD)
        writes = []

        def timer_access(c, pc, size, user):
            ins = int.from_bytes(c.mem_read(pc, 4), "little")
            if ins == 0xD53BE330:
                c.reg_write(arm.UC_ARM64_REG_X16, ctl)
            elif ins == 0xD51BE330:
                writes.append(c.reg_read(arm.UC_ARM64_REG_X16))
            elif ins != 0xD51BE34A:
                return
            c.reg_write(arm.UC_ARM64_REG_PC, pc + 4)

        cpu.hook_add(u.UC_HOOK_CODE, timer_access)
        cpu.emu_start(ts, resume, count=24)
        assert cpu.reg_read(arm.UC_ARM64_REG_PC) == resume
        assert writes == ([ctl & ~2] if ctl & 3 == 3 else []), (ctl, writes)
        assert (
            cpu.reg_read(arm.UC_ARM64_REG_X16) == 0x1234
            and cpu.reg_read(arm.UC_ARM64_REG_X17) == 0xABCD
            and cpu.reg_read(arm.UC_ARM64_REG_SP) == S + 256
        )
    print("timer states 0..7, return and register preservation PASS")

    # Simulate EL1 register accesses, executing actual generated instructions.
    def check_ipi(c, base, ids):
        irq = base + 0x4AB008
        out = []

        def sysreg(c, pc, size, user):
            ins = int.from_bytes(c.mem_read(pc, 4), "little")
            if ins == 0xD53800AA:
                c.reg_write(arm.UC_ARM64_REG_X10, 0x80000000 | mp)
            elif ins & ~31 == 0xD518CBA0:
                out.append(c.reg_read(arm.UC_ARM64_REG_X0 + (ins & 31)))
            else:
                return
            c.reg_write(arm.UC_ARM64_REG_PC, pc + 4)

        c.hook_add(u.UC_HOOK_CODE, sysreg)
        for mp in ids:
            for payload in [0x3000001, (1 << 40) | (9 << 24)]:
                out.clear()
                regs = [arm.UC_ARM64_REG_X9 + i for i in range(4)] + [
                    arm.UC_ARM64_REG_SP,
                    arm.UC_ARM64_REG_NZCV,
                ]
                for r, x in zip(regs, [52, payload, 81, 37, S + 0xF0000, 0xB0000000]):
                    c.reg_write(r, x)
                before = [c.reg_read(r) for r in regs]
                c.emu_start(irq, irq + 4, count=215)
                assert c.reg_read(arm.UC_ARM64_REG_PC) == irq + 4 and before == [
                    c.reg_read(r) for r in regs
                ]
                groups = {}
                for x in ids:
                    if x == mp:
                        continue
                    key = (
                        ((x >> 8 & 255) << 16)
                        | ((x >> 16 & 255) << 32)
                        | ((x >> 32 & 255) << 48)
                    )
                    groups[key] = groups.get(key, 0) | (1 << (x & 15))
                expected = (
                    [k | v | (9 << 24) for k, v in groups.items()]
                    if payload >> 40
                    else [payload]
                )
                assert sorted(out) == sorted(expected), (out, expected)

    check_ipi(e, V, range(8))
    if not shift and not alt:
        for n in range(2, 9):
            ids = [0, 3, 0x102, 0x107, 0x20008, 0x100000001, 0x100000002, 0x200000003][
                :n
            ]
            c = emulator(n, ids[::-1])
            c.mem_map(P, 0x1300000)
            c.mem_write(P, d)
            c.mem_write(M + 56, q(P))
            c.mem_write(M + 104, q(1) + q(0x5234))
            c.mem_write(M + 120, q(ts) + q(t))
            c.mem_write(P + ts, jump(ts, t))
            c.mem_write(P + t, bytes(e.mem_read(P + t, 24)))
            c.mem_write(S, bytes.fromhex("000080d2c0035fd6"))
            c.reg_write(arm.UC_ARM64_REG_LR, S + 16)
            c.emu_start(F + sy("finish"), S + 16, count=160000000)
            assert c.mem_read(M + 112, 8) == q(0x15213)
            check_ipi(c, P, ids)
            print("sparse", n, "SGI routing PASS")
            # Exercise sparse MPIDR through both retry and physical entry.
            target = ids[-1]

            def sparse(c, pc, size, user):
                if pc == S + 64:
                    calls.append(
                        [c.reg_read(arm.UC_ARM64_REG_X0 + i) for i in range(4)]
                    )
                    c.reg_write(
                        arm.UC_ARM64_REG_X0,
                        (-2 if len(calls) == 1 else 0) & ((1 << 64) - 1),
                    )
                    c.reg_write(arm.UC_ARM64_REG_PC, c.reg_read(arm.UC_ARM64_REG_LR))
                if pc == entry:
                    c.reg_write(arm.UC_ARM64_REG_X9, target | 0x80000000)
                    c.reg_write(arm.UC_ARM64_REG_PC, pc + 4)

            c.hook_add(u.UC_HOOK_CODE, sparse)
            calls.clear()
            for i, a in enumerate([0xC4000003, target, S + 32, 0x1337]):
                c.reg_write(arm.UC_ARM64_REG_X0 + i, a)
            c.reg_write(arm.UC_ARM64_REG_X15, S + 64)
            c.emu_start(P + site, P + site + 4, count=300)
            assert calls[1] == [0xC4000003, target, entry, 0]
            c.emu_start(entry, S + 32, count=160)
            assert (
                c.reg_read(arm.UC_ARM64_REG_PC) == S + 32
                and c.reg_read(arm.UC_ARM64_REG_X0) == 0x1337
            )
            print("sparse", n, "CPU_ON PASS")


if __name__ == "__main__":
    if sys.argv[1:] == ["--image"]:
        sys.stdout.buffer.write(
            fixture().get_memory_mapped_image().ljust(0x124A000, bytes(1))
        )
    else:
        run()
