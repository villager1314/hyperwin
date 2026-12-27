set -eu
python3 agent.py
${ZIG:-zig} cc -target aarch64-windows-gnu -O2 -s -I. -o hwagent.exe agent16.c -lntdll -lwtsapi32 -luserenv -liphlpapi -ladvapi32 -lole32 -lshell32 -luser32
