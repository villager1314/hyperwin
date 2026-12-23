# HyperWin Lab R13 for MediaTek GenieZone
Experimental incremental build. Use a copy of the VM disk. This is not a device-tested release.
Based on villager1314/hyperwin lab/mtk-timer R12 (9457e696730d47c9865be9d8c8008664b7637dc1).
Credits to nanofuxion/hyperwin for HyperWin, issue #3 Test11 SGI and topology design and the included upstream Android classes.dex, huughjjnm for mapping experiments and dt0-imsyu/U-AVF for the earlier public research. The Lab EFI adapter is built here from R12, without importing U-AVF code.
Upstream discussion https://github.com/nanofuxion/hyperwin/issues/3#issuecomment-7972710355

## Build
Run on Linux x86_64 with Python 3.12 venv, gcc with UBSan, unzip and sha256sum.
Supply input/HyperWin-Lab-Test8-R4.apk, input/kernel.zip containing ntoskrnl.exe 10.0.26100.9457, and input/hyperwin-0.1.4-issue3-test11.apk from
https://github.com/nanofuxion/hyperwin/releases/download/v0.1.4-issue3-test/hyperwin-0.1.4-issue3-test11.apk
Install requirements.txt with pip, then bash reproduce.sh. Sign r9/unsigned.apk using the original Lab key locally. The historical r9 path remains for reproducibility. Inputs, credentials and Windows binaries are excluded.
Signed Lab APK SHA256 1582b5836e7090da1163be6766fed618f884fe218211ebc9333bae012070fca1

## Changes
R4 base remains. On accepted MADT/FADT, scan CPU_ON literal users and their indirect call, require original HVC worker checks and bounded unwind coverage. Keep original first call and retry -2 with context zero on valid secondary CPUs. CPU0 must have affinity zero. Sorted unique enabled MPIDRs, 2 to 8, Aff0 below 16. Seven one-shot slots. CPU hotplug and retries after a failed second call are untested.
SGI requires one matching MSR in .text, validated IRM builder, barrier and in-function branch. Build per-sender group masks in advance. Explicit writes pass through. No changes to recipient semantics intended.
Move the active periodic timer path to .text slack with conditional unmask. The R4 stub remains present but is bypassed on success. Single core and rejected installs retain baseline firmware behavior. 4 KiB PE layout, section attributes, zero padding, CPU_ON wrapper, timer baseline and unwind assumptions still apply. Kernel image is modified in RAM. No cross-build guarantee.
Test11 DEX changes the merged size above 3072 MiB to 1792 MiB. R13 firmware uses ACPI topology to gate installation independently of the Android merge flag. Test with merge enabled, experimental topology off and built-in firmware.
## Diagnostics
marks indexed from zero, hex. marks[14] low 16 bits 5213, next byte 01 success. 02 image, 03 section, 04 CPU_ON, 05/06 padding, 07 prerequisite, 08 SGI, 09 timer, 0a unwind. Earlier baseline markers may remain if topology rejected. On success marks[16] timer RVA, [17] SGI RVA, [18] CPU_ON RVA in upper word and core count in lower, [19] data/code RVAs. [12] records only retry-path AP arrivals. 15213 and 1015213 are example successes. Never interpret as desktop confirmation.
Offline tests model platform calls and system registers. No real interrupt delivery, power, ACPI firmware boot, Windows stability or Android 17 memory validation is implied. Check 3 GiB 1 then 8 cores before increasing memory. Keep R12 for rollback.
