# HyperWin Lab R12 · iPA2575 experimental firmware

Incremental build from the R4 base. R10 history and attribution: https://github.com/villager1314/hyperwin/tree/00d88154354869289404adff0e4f80fc994f9e6d/lab/mtk-smp-r10

Linux x86_64, Python 3.12 venv, GCC, UBSan, unzip and sha256sum. Supply input/HyperWin-Lab-Test8-R4.apk and input/kernel.zip containing ntoskrnl.exe from the 26100.9457 test fixture. Install requirements.txt with pip and run bash reproduce.sh. Sign r9/unsigned.apk locally. r9 remains the directory name. Test fixture addresses in Python and test.c are offline assertions only.

At boot the eight-core add-on parses loaded PE headers, bounds the text scan and checks selected ARM64 unwind records for CPU_ON, IPI and timer sites. R11a timer semantics retained. No online symbols. Image layout may vary but matching still requires compatible instructions, KSCP offset for alternate calls, 4 KiB section alignment, image <=64 MiB, compatible unwind data and enough empty final-page padding. Zero padding is not guaranteed reserved by Windows. This still modifies the in-memory kernel. R4 baseline logic is unchanged. Use a disk copy and keep the working R10 package.

marks[14] success 15212 or 1015212. Status bits 16..23 indicate 2 image, 3 sections, 4 CPU_ON, 5/6 code/data slack, 7 prerequisites, 8 IPI, 9 timer, 10 decimal unwind validation. R12 writes nothing to the kernel on mismatch, leaving the R4 baseline. marks[19] upper/lower halves report data/code RVAs on success. marks[12] shows relay arrival only.
Synthetic layout test changes image size and both section lengths. Modeled HVC, MPIDR and timer registers cannot confirm actual interrupts, thermal behavior or other Windows builds.
