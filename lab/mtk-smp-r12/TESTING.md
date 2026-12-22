# HyperWin Lab Test8 R12 · help wanted

Unofficial build for MediaTek GenieZone. R12 reached the Windows ARM64 desktop on iPA2575. The test kernel was 10.0.26100.9457. Other builds and repeat cold boots still need verification. Use a disposable disk copy. The firmware changes the loaded kernel in memory.

## Reproduce and report

1. Start with built-in firmware, 8 vCPUs, 5 GB RAM, merged mapping on, Experimental CPU topology off. Report the Windows build, kernel version, Android build and logical processor count. Capture the latest boot using `adb shell "logcat -b all -d -s HyperWinDbg:V | grep marks | tail -5"`. See README.md for decoding.
2. Check Start and File Explorer Home versus opening C:\ directly. One sample showed 100% disk active time and 307 ms average response while Microsoft Edge Installer was the busiest process. Repeat after installation settles. Compare disk queue, latency and top I/O processes before drawing conclusions about VirtIO.
3. Measure foreground idle vCPU usage and temperatures after the same warm-up interval as R10. Report sensor name, charging state and ambient conditions. A single temperature reading does not establish a power improvement.

[File an issue](https://github.com/villager1314/hyperwin/issues) or target lab/mtk-timer with a PR. Redact personal paths and identifiers. Do not upload Microsoft binaries, signing material or VM disks.

## Build boundaries

The source is an incremental firmware project. The exact R4 base APK is a separate prerequisite and is not bundled. The published R12 APK is for testing and cannot replace that build input. The included tests use a local kernel fixture. Drivers retain the base build signatures. APK updates require the original HyperWin Lab signing identity.

Thanks to nanofuxion for HyperWin and dt0-imsyu for [U-AVF's published SMP findings](https://github.com/dt0-imsyu/U-AVF/blob/2b8a8619c8e2d8e815d7f121fac993c2ba937198/docs/WINDOWS_SMP_PSCI_BOUNDARY_2026-10-11.md).

APK SHA-256: `d6b82d2028f21231ee74a340f9777a0287f8116fa7c58cb6d6c18d0a3072bab6`
