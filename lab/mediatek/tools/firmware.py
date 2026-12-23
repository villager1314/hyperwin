"""Build-time relay header generation and R4 EFI linking."""

import re, struct, sys
from pathlib import Path
import pefile


def symbols():
    delta = pefile.PE("firmware/baseline/COMPAT.EFI").OPTIONAL_HEADER.SizeOfImage - 4096
    origin = pefile.PE("build/add.efi").OPTIONAL_HEADER.ImageBase
    table = Path("build/map").read_text()

    def lookup(name):
        match = re.search(r"\b" + name + r"\s+([a-f0-9]+)", table)
        if not match:
            raise ValueError(f"Missing link symbol: {name}")
        return int(match[1], 16) - origin + delta

    return lookup


def generate():
    b = open("build/relay.o", "rb").read()
    t = struct.unpack_from("<Q", b, 40)[0]
    s = struct.unpack_from("<H", b, 58)[0]
    num = struct.unpack_from("<H", b, 60)[0]
    for i in range(1, num):
        a = t + s * i
        typ, fl = struct.unpack_from("<IQ", b, a + 4)
        assert typ not in (4, 9)
        if fl & 4:
            x, n = struct.unpack_from("<QQ", b, a + 24)
            code = b[x : x + n]
    off = code.index(struct.pack("<Q", 0x52390000F00DCAFE))
    ap = code.index(bytes.fromhex("a90038d5"))
    print(off, ap, len(code))
    open("build/relay.h", "w").write(
        "#define LIT %d\n#define AP %d\nstatic const unsigned char relay[]={%s};\n"
        % (off, ap, ",".join(map(str, code)))
    )
    assert code[-4:] == bytes.fromhex("00000014")
    with open("build/relay.h", "a") as f:
        f.write("#define TIMER %d\n" % (len(code) - 40))
    with open("build/relay.h", "a") as f:
        f.write("#define DELTA %d\n" % code.index(struct.pack("<I", 0xABBA1234)))

    send = code.index(bytes.fromhex("e92bbda9"))
    assert code[send + 8 : send + 12] == bytes.fromhex("e90300aa")
    assert not any(code[send - 640 : send])
    open("build/relay.h", "a").write(f"#define SEND {send}\n#define ROWS {send-640}\n")


def link():
    r = pefile.PE("firmware/baseline/COMPAT.EFI")
    a = pefile.PE("build/add.efi")
    out = bytearray(open("firmware/baseline/COMPAT.EFI", "rb").read())

    def w(fmt, at, v):
        struct.pack_into("<" + fmt, out, at, v)

    delta = r.OPTIONAL_HEADER.SizeOfImage - 4096
    sy = symbols()
    assert not any(t.Size for t in a.OPTIONAL_HEADER.DATA_DIRECTORY)
    for i, s in enumerate(a.sections):
        off = r.sections[-1].get_file_offset() + 40 * (i + 1)
        assert not any(out[off : off + 40]) and off + 40 <= 1024
        out[off : off + 40] = s.__pack__()
        w("8s", off, [b".cpu9", b".cfg9", b".var9"][i])
        w("I", off + 12, s.VirtualAddress + delta)
        w("I", off + 20, len(out) if s.SizeOfRawData else 0)
        out += s.get_data()
    w("H", r.FILE_HEADER.get_field_absolute_offset("NumberOfSections"), 6)
    for name in ["SizeOfCode", "SizeOfInitializedData", "SizeOfUninitializedData"]:
        w(
            "I",
            r.OPTIONAL_HEADER.get_field_absolute_offset(name),
            getattr(r.OPTIONAL_HEADER, name) + getattr(a.OPTIONAL_HEADER, name),
        )
    w(
        "I",
        r.OPTIONAL_HEADER.get_field_absolute_offset("SizeOfImage"),
        a.OPTIONAL_HEADER.SizeOfImage + delta,
    )
    w(
        "I",
        r.OPTIONAL_HEADER.get_field_absolute_offset("AddressOfEntryPoint"),
        sy("entry"),
    )
    b = sy("baseline")
    j = pefile.PE(data=bytes(out)).get_offset_from_rva(b)
    assert out[j : j + 4] == bytes.fromhex("00000014")
    w(
        "I",
        j,
        0x14000000 | (((r.OPTIONAL_HEADER.AddressOfEntryPoint - b) // 4) & 0x3FFFFFF),
    )
    assert out[1024:18432] == open("firmware/baseline/COMPAT.EFI", "rb").read()[1024:]
    open("build/COMPAT.EFI", "wb").write(out)
    print("efi size", len(out))


if __name__ == "__main__":
    {"generate": generate, "link": link}[sys.argv[1]]()
