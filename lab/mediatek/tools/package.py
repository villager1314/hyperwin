"""Repackage verified upstream Test 11 with Lab identity and both EFI copies."""

import copy
import hashlib
from pathlib import Path
import struct
import sys
import zipfile

APP = "dev.hyperwin.app"
LAB = "dev.hyperwin.lab.timer5"
EFI = "assets/machine/efi/COMPAT.EFI"
ESP = "assets/setup-esp.img"


def manifest(data):
    # Test 11 uses a UTF-16 string pool with no styles. Keep all IDs,
    # including the Java component names under the upstream namespace.
    pool = 8
    kind, header, size, count, styles, flags, start, style_offset = struct.unpack_from(
        "<HH6I", data, pool
    )
    assert (kind, header, styles, flags, style_offset) == (1, 28, 0, 0, 0)
    assert start == header + count * 4
    result = bytearray(data[: pool + start])
    names = {
        APP + suffix: LAB + suffix
        for suffix in (
            "",
            ".DYNAMIC_RECEIVER_NOT_EXPORTED_PERMISSION",
            ".androidx-startup",
            ".shizuku",
        )
    }
    names["HyperWin"] = "HyperWin Lab"
    for i in range(count):
        slot = pool + header + i * 4
        pos = pool + start + struct.unpack_from("<I", data, slot)[0]
        length = struct.unpack_from("<H", data, pos)[0]
        assert length < 0x8000
        value = data[pos + 2 : pos + 2 + 2 * length].decode("utf-16-le")
        raw = names.pop(value, value).encode("utf-16-le")
        struct.pack_into("<I", result, slot, len(result) - pool - start)
        result.extend(struct.pack("<H", len(raw) // 2) + raw + bytes(2))
    assert not names
    result.extend(bytes(-len(result) % 4))
    struct.pack_into("<I", result, pool + 4, len(result) - pool)
    result.extend(data[pool + size :])
    struct.pack_into("<I", result, 4, len(result))
    return result


def resources(data):
    def field(name):
        return name.encode("utf-16-le").ljust(256, bytes(1))

    assert data.count(field(APP)) == 1
    return data.replace(field(APP), field(LAB))


def replace_esp(data, previous, firmware):
    # Fixed FAT12 geometry of the SHA-256 pinned Test 11 image.
    image = bytearray(data)
    entry = 4736
    assert image[entry : entry + 11] == b"COMPAT  EFI"
    first, size = struct.unpack_from("<HI", image, entry + 26)
    assert first == 352 and size == len(previous) and size % 512 == 0
    offset = 183296
    assert image[offset : offset + size] == previous
    assert image[512:2048] == image[2048:3584]
    assert firmware and len(firmware) % 512 == 0
    assert offset + len(firmware) <= len(image)

    def fat(n, value=None):
        i = 512 + 3 * n // 2
        shift = 4 * (n % 2)
        word = struct.unpack_from("<H", image, i)[0]
        if value is None:
            return (word >> shift) & 4095
        word = (word & ~(4095 << shift)) | (value << shift)
        struct.pack_into("<H", image, i, word)

    old_end = first + size // 512 - 1
    end = first + len(firmware) // 512 - 1
    assert all(fat(i) == i + 1 for i in range(first, old_end))
    assert fat(old_end) >= 4088
    assert all(fat(i) == 0 for i in range(old_end + 1, end + 1))
    for i in range(first, end):
        fat(i, i + 1)
    fat(end, 4095)
    for i in range(end + 1, old_end + 1):
        fat(i, 0)
    image[2048:3584] = image[512:2048]
    struct.pack_into("<I", image, entry + 28, len(firmware))
    image[offset : offset + len(firmware)] = firmware
    if size > len(firmware):
        image[offset + len(firmware) : offset + size] = bytes(size - len(firmware))
    return image


def package(path):
    firmware = Path("build/COMPAT.EFI").read_bytes()
    target = Path("build/unsigned.apk")
    with zipfile.ZipFile(path) as source:
        assert (
            hashlib.sha256(source.read("classes.dex")).hexdigest()
            == "6b231df49ade55edbf108619cd2171751c0e538fddef32a71244c29d60451140"
        )
        changes = {
            EFI: firmware,
            ESP: replace_esp(source.read(ESP), source.read(EFI), firmware),
            "AndroidManifest.xml": manifest(source.read("AndroidManifest.xml")),
            "resources.arsc": resources(source.read("resources.arsc")),
        }
        temp = target.with_suffix(".tmp")
        with zipfile.ZipFile(temp, "w") as output:
            for item in source.infolist():
                name = item.filename
                if name.startswith("META-INF/") and name.endswith(
                    (".SF", ".RSA", ".DSA", ".EC", "MANIFEST.MF")
                ):
                    continue
                data = changes.pop(name) if name in changes else source.read(item)
                info = copy.copy(item)
                info.extra = b""
                if not info.compress_type:
                    alignment = 16384 if name.endswith(".so") else 4
                    pad = -(output.fp.tell() + 30 + len(name.encode())) % alignment
                    if pad:
                        info.extra = struct.pack("<HH", 0xFFFF, pad) + bytes(pad)
                output.writestr(info, data)
        assert not changes
        temp.replace(target)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Package checks require Python assertions")
    package(sys.argv[1])
