import zipfile as z, struct as t, copy, hashlib, sys


def package():
    with z.ZipFile(sys.argv[1]) as up:
        dex = up.read("classes.dex")
    assert (
        hashlib.sha256(dex).hexdigest()
        == "6b231df49ade55edbf108619cd2171751c0e538fddef32a71244c29d60451140"
    )
    old = "input/HyperWin-Lab-Test8-R4.apk"
    new = "build/unsigned.apk"
    c = open("build/COMPAT.EFI", "rb").read()

    def fat(e, n, v=None):
        i = 512 + 3 * n // 2
        x = t.unpack_from("<H", e, i)[0]
        if v is None:
            return (x >> (4 * (n % 2))) & 4095
        t.pack_into("<H", e, i, (x & 15) | (v << 4) if n % 2 else (x & 61440) | v)

    with z.ZipFile(old) as a, z.ZipFile(new, "w") as b:
        for x in a.infolist():
            k = x.filename
            if k in [
                "META-INF/HYPERWIN.SF",
                "META-INF/HYPERWIN.RSA",
                "META-INF/MANIFEST.MF",
            ]:
                continue
            d = a.read(x)
            if k == "classes.dex":
                d = dex
            if k == "assets/machine/efi/COMPAT.EFI":
                d = c
            if k == "assets/setup-esp.img":
                e = bytearray(d)
                end = 351 + len(c) // 512
                assert (
                    e[183296 : 183296 + 18432] == open("build/r4.efi", "rb").read()
                    and fat(e, 387) >= 4088
                    and len(c) % 512 == 0
                )
                for i in range(388, end + 1):
                    assert fat(e, i) == 0
                    fat(e, i - 1, i)
                fat(e, end, 4095)
                e[2048:3584] = e[512:2048]
                t.pack_into("<I", e, 4736 + 28, len(c))
                e[183296 : 183296 + len(c)] = c
                d = e
                assert (
                    all(fat(e, i) == i + 1 for i in range(352, end))
                    and fat(e, end) == 4095
                )
            y = copy.copy(x)
            y.extra = b""
            if not y.compress_type:
                pad = -(b.fp.tell() + 30 + len(k.encode())) % (
                    16384 if k.endswith(".so") else 4
                )
                if pad:
                    y.extra = t.pack("<HH", 0xFFFF, pad) + bytes(pad)
            b.writestr(y, d)


if __name__ == "__main__":
    package()
