#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONOPTIMIZE=0
mkdir -p build
base=firmware/baseline/COMPAT.EFI
donor=input/hyperwin-0.1.4-issue3-test11.apk
check() {
    printf '%s  %s\n' "$1" "$2" | sha256sum -c -
}
firmware() {
    check 55d244d830368077974d56f232412093a8ee67d0fe85b652272b959b572fd465 "$base"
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
        check 580f613dc549edd253c60407349d31252835863727933b34c3a4f4e293b9276d "$donor"
        firmware
        tests
        python -m tools.package "$donor"
        ;;
    *) echo "Usage: bash build.sh [firmware|test|package]" >&2; exit 2 ;;
esac
