#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
case "${1:-}" in
  ""|--test) ;;
  *) echo "Usage: bash reproduce.sh [--test]" >&2; exit 2 ;;
esac
export PYTHONOPTIMIZE=0
echo '819bd06570249bedfc9962939b730508adc7d3d99d61c0f3155413efa092d645  input/HyperWin-Lab-Test8-R4.apk' | sha256sum -c -
unzip -p input/HyperWin-Lab-Test8-R4.apk assets/machine/efi/COMPAT.EFI >r4.efi
python -m ziglang clang -target aarch64-none-elf -c r9/relay.S -o r9/relay.o
python r9/gen.py
bash r9/build.sh
python merge9.py
if [[ ${1:-} == --test ]]; then
  gcc -O2 -fsanitize=undefined -fno-sanitize-recover=all r9/test.c -o r9/test
  python -c 'from k9 import *;sys.stdout.buffer.write(d.ljust(0x124a000,bytes(1)))' | r9/test
  ALTERNATE=0 python run9.py
  ALTERNATE=1 python run9.py
fi
python pack9.py
sha256sum r9/COMPAT.EFI r9/unsigned.apk
