#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONOPTIMIZE=0
mkdir -p build
base=input/HyperWin-Lab-Test8-R4.apk
donor=${DEX_APK:-input/hyperwin-0.1.4-issue3-test11.apk}
check() {
    printf '%s  %s\n' "$1" "$2" | sha256sum -c -
}
firmware() {
    check 819bd06570249bedfc9962939b730508adc7d3d99d61c0f3155413efa092d645 "$base"
    unzip -p "$base" assets/machine/efi/COMPAT.EFI > build/r4.efi
    root=$(python -c 'import ziglang,pathlib;print(pathlib.Path(ziglang.__file__).parent)')
    zig="$root/zig"
    "$zig" clang -target aarch64-none-elf -c firmware/relay.S -o build/relay.o
    python -m tools.firmware generate
    "$zig" clang -target aarch64-pc-windows-msvc -ffreestanding -fno-stack-protector \
        -fshort-wchar -mno-red-zone -fno-builtin -O2 -isystem "$root/lib/include" \
        -Ibuild -c firmware/compat.c -o build/init.obj
    "$zig" clang -target aarch64-pc-windows-msvc -c firmware/base.S -o build/base.obj
    "$zig" lld-link -subsystem:efi_boot_service_driver -entry:entry -out:build/add.efi \
        build/init.obj build/base.obj -map:build/map
    python -m tools.firmware link
}
tests() {
    gcc -O2 -fsanitize=undefined -fno-sanitize-recover=undefined -Ifirmware -Ibuild tests/test_install.c -o build/test
    python -m tests.emulate --image | build/test
    SHIFT=0 ALTERNATE=0 python -m tests.emulate
    SHIFT=0 ALTERNATE=1 python -m tests.emulate
    SHIFT=1 ALTERNATE=1 python -m tests.emulate
}
case ${1:-package} in
    firmware) firmware ;;
    test) firmware; tests ;;
    package)
        if [[ -n ${DEX_APK:-} ]]; then
            check 1582b5836e7090da1163be6766fed618f884fe218211ebc9333bae012070fca1 "$donor"
        else
            check 580f613dc549edd253c60407349d31252835863727933b34c3a4f4e293b9276d "$donor"
        fi
        firmware
        tests
        python -m tools.package "$donor"
        ;;
    *) echo "Usage: bash build.sh [firmware|test|package]" >&2; exit 2 ;;
esac
