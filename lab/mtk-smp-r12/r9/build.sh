set -e
ZIGROOT=$(python -c 'import ziglang, pathlib; print(pathlib.Path(ziglang.__file__).parent)')
Z="$ZIGROOT/zig"
"$Z" clang -target aarch64-pc-windows-msvc -ffreestanding -fno-stack-protector -fshort-wchar -mno-red-zone -fno-builtin -O2 -isystem "$ZIGROOT/lib/include" -c r9/init.c -o r9/init.obj
"$Z" clang -target aarch64-pc-windows-msvc -c r9/base.S -o r9/base.obj
"$Z" lld-link -subsystem:efi_boot_service_driver -entry:entry -out:r9/add.efi r9/init.obj r9/base.obj -map:r9/map
