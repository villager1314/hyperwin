# HyperWin Lab R13 for MediaTek GenieZone
Experimental incremental build. Use a copy of the VM disk. This is not a device-tested release.
Based on villager1314/hyperwin lab/mtk-timer R12 (9457e696730d47c9865be9d8c8008664b7637dc1).
Credits to nanofuxion/hyperwin for HyperWin, issue #3 Test11 SGI and topology design and the upstream Android package, huughjjnm for mapping experiments and dt0-imsyu/U-AVF for the earlier public research. The Lab EFI adapter is built here from R12, without importing U-AVF code.
Upstream discussion https://github.com/nanofuxion/hyperwin/issues/3#issuecomment-7972710355

## Build and test

Run from `lab/mediatek` on Linux x86_64 with Python 3.12, GCC (including
UBSan), Bash and sha256sum. Build outputs stay in `build/`.
No R4 or R13 APK is required. The 18 KiB binary baseline at
`firmware/baseline/COMPAT.EFI` comes from the Lab R4 APK (entry
`assets/machine/efi/COMPAT.EFI`). Its SHA-256 is checked before linking.
The baseline is still a binary dependency. Only the adapter is compiled here.

1. Create a venv, activate it and run `python -m pip install -r requirements.txt`.
2. Run `bash build.sh firmware` to produce `build/COMPAT.EFI`. No APK or
   Windows kernel file is needed for this step.
3. For tests, create `input/` and provide `input/kernel.zip` containing
   `ntoskrnl.exe` (10.0.26100.9457) at the archive root. Run `bash build.sh test`
   to rebuild and run native checks and all three Unicorn scenarios.
4. For packaging, also download [upstream Test 11](https://github.com/nanofuxion/hyperwin/releases/download/v0.1.4-issue3-test/hyperwin-0.1.4-issue3-test11.apk)
   into `input/hyperwin-0.1.4-issue3-test11.apk` and run `bash build.sh package`.
   This checks the upstream hash, rebuilds, tests, applies the Lab package
   ID and label, and updates both EFI copies. The manifest and FAT12
   layout are specific to this upstream build. The old DEX_APK option
   is no longer used.
5. Sign `build/unsigned.apk` locally with the original Lab key for upgrades.
   Never commit keys, Windows files, input APKs or generated images.

## Source map

- `firmware/compat.c` installs the hooks. Topology and PE scanning live in
  private headers to preserve the original single translation unit.
- `firmware/relay.S` contains the CPU, interrupt and timer routines.
  `base.S` provides the branch patched at link time.
- `tools/firmware.py` generates the relay header and links the adapter.
  `tools/package.py` preserves the Test 11 DEX and updates both EFI copies.
- `tests/` contains the native and emulated checks. Importing the tools
  does not build or overwrite the EFI.

Original R13 snapshot and historical test log: [591e809](https://github.com/villager1314/hyperwin/tree/591e80958a78d198261741967ac70e8dece4869c/lab/mtk-smp-r13).

## Changes
The R4 EFI baseline remains. On accepted MADT/FADT, scan CPU_ON literal users and their indirect call, require original HVC worker checks and bounded unwind coverage. Keep original first call and retry -2 with context zero on valid secondary CPUs. CPU0 must have affinity zero. Sorted unique enabled MPIDRs, 2 to 8, Aff0 below 16. Seven one-shot slots. CPU hotplug and retries after a failed second call are untested.
SGI requires one matching MSR in .text, validated IRM builder, barrier and in-function branch. Build per-sender group masks in advance. Explicit writes pass through. No changes to recipient semantics intended.
Move the active periodic timer path to .text slack with conditional unmask. The R4 stub remains present but is bypassed on success. Single core and rejected installs retain baseline firmware behavior. 4 KiB PE layout, section attributes, zero padding, CPU_ON wrapper, timer baseline and unwind assumptions still apply. Kernel image is modified in RAM. No cross-build guarantee.
Test11 DEX changes the merged size above 3072 MiB to 1792 MiB. R13 firmware uses ACPI topology to gate installation independently of the Android merge flag. Test with merge enabled, experimental topology off and built-in firmware.
## Diagnostics
marks indexed from zero, hex. marks[14] low 16 bits 5213, next byte 01 success. 02 image, 03 section, 04 CPU_ON, 05/06 padding, 07 prerequisite, 08 SGI, 09 timer, 0a unwind. Earlier baseline markers may remain if topology rejected. On success marks[16] timer RVA, [17] SGI RVA, [18] CPU_ON RVA in upper word and core count in lower, [19] data/code RVAs. [12] records only retry-path AP arrivals. 15213 and 1015213 are example successes. Never interpret as desktop confirmation.
Offline tests model platform calls and system registers. No real interrupt delivery, power, ACPI firmware boot, Windows stability or Android 17 memory validation is implied. Check 3 GiB 1 then 8 cores before increasing memory. Keep R12 for rollback.
