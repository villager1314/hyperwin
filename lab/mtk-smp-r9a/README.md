# HyperWin Lab R9a · Windows ARM64 八核开发交接

**当前任务是验证 R9a 在真机上是否接入 Windows 的 CPU_ON 路径。** 已验证 CPU1 在固件实验中能运行跳板。尚未确认 Windows 八核上线。请把能启动的 R4 单核盘留作对照，用磁盘副本测试。

## 仓库与协作入口

维护者为 [@villager1314](https://github.com/villager1314)。请在 [villager1314/hyperwin](https://github.com/villager1314/hyperwin) 的 [lab/mtk-timer 分支](https://github.com/villager1314/hyperwin/tree/lab/mtk-timer) 协作。R9a 增量源码位于 `lab/mtk-smp-r9a/`。提交变更或发起 PR 时以 `lab/mtk-timer` 为目标。

```bash
git clone --branch lab/mtk-timer https://github.com/villager1314/hyperwin.git
cd hyperwin
```

## Windows 驱动与签名约定

| 组件 | 仓库源码 | APK 内的位置 |
| --- | --- | --- |
| PCI 总线 | [guest/drivers/hwpci](../../guest/drivers/hwpci/) | `assets/machine/drivers/hwpci.sys` |
| 键鼠与手柄输入 | [guest/drivers/hwvsinput](../../guest/drivers/hwvsinput/) | `assets/machine/drivers/hwvsinput.sys` 和 `assets/machine/guest/gpu/hwvsinput.sys` |
| Triton 显示 | [gpu/guest/triton](../../gpu/guest/triton/) | `assets/machine/guest/gpu/hwtriton/` |

Windows 驱动允许沿用上游测试签名。R9a 继承 R4 的驱动，以上三个 SYS 的内嵌证书均为 `CN=HyperWin Test Driver Signing`。保留 viostor 和 viosock 的微软签名。修改驱动后须重新签名并在测试虚拟机中确认加载，不能沿用修改前的签名。修改 hwvsinput 时核对两份副本。当前 R9a 打包脚本只替换固件，单独编译驱动不会自动将其装入 APK。

## 先看实测证据

| 版本 | 已知结果 | 还不能推出什么 |
| --- | --- | --- |
| Test8 R4 | vivo iPA2575 / MT8799，GenieZone，1 核、5 GB、合并映射开启，进入 Windows 桌面 | 多次冷启动的稳定性尚未验证 |
| R6 / R7 | FDT 与 MADT 均为 8 核，MPIDR 0–7，PSCI 1.0/HVC。AFFINITY_INFO64 八次均为 -1，Windows 报 0xA0 | 查询失败不能证明 CPU_ON 失败。未取得 0xA0 的完整子参数 |
| R8 | 固件独立试验，CPU_ON64 返回 0，CPU1 报 MPIDR 0x80000001，零 context 后恢复测试 X0。八核模式主动停在固件。单核曾报 ACPI BIOS ERROR，换回 R4 能进桌面 | 未测试 Windows 的副核入口，未定位 ACPI 报错根因 |
| R9 | 真机 marks[14] = 45239，指令校验失败，跳板未安装 | 不能据此认定 Windows 返回了 -2 |
| R9a | 两种合法调用形式、七个槽乱序交接和异常路径已做本地模拟 | 待真机采样 |

## 构建

本目录是 R4 上的增量实验。直接运行仓库根目录的 Gradle 构建不会包含它。现有 guest/efi/trace.c 属于较早的 Timer 实验，不能代替 R4 固件。请向维护者单独取得 R4 安装包。仓库不包含 APK、微软内核、磁盘、密钥或设备日志。

在 Linux x86_64 上使用 Python 3.12、unzip、sha256sum。完整测试再装 GCC 和 UBSan。先在仓库根目录执行以下命令。

```bash
git switch lab/mtk-timer
cd lab/mtk-smp-r9a
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
mkdir -p input
```

将 HyperWin-Lab-Test8-R4.apk 放到 input/。仅打包执行 `bash reproduce.sh`。脚本首先校验 R4 SHA-256，错误时停止。完整模拟另需 input/kernel.zip，根目录包含从自己的 Windows ARM64 虚拟机导出的 ntoskrnl.exe。运行 `bash reproduce.sh --test`。无需 hal.dll。采用的内核文件版本为 10.0.26100.9457，PE 时间戳 409ce488，SizeOfImage 124a000。Windows 显示的系统版本可以不同。

| 本地复现产物 | SHA-256 |
| --- | --- |
| r9/COMPAT.EFI | `3aa13ac061f19e21a152bea212ba8974866a5ea4efde6b0118b53a91a765e805` |
| r9/unsigned.apk | `988b8747f3d28c0e3d5e228cc35888ac96fd839092e76aaabf16ac0f3b397152` |

### Android Lab APK 发布

向现有 Lab 用户分发时，包名固定为 `dev.hyperwin.lab.timer5`，由维护者 villager1314 用其原有的 `CN=HyperWin Lab` 证书签名。协作者交付源码、测试记录或未签名产物即可。不要将个人调试签名用于覆盖更新，不要索取或提交私钥、密钥库及密码。

发布前用 Android Build Tools 核对已签名 APK，确认 v3 验证通过并逐字比对证书 SHA-256。只看证书名称无法确认能否覆盖安装。

```bash
apksigner verify --verbose --print-certs HyperWin-Lab-Test8-R9a.apk
```

R9a 实测 APK 证书 SHA-256 为 `2abcaa445f7af5caa5c1ebc26447ebe72919295951a6df043481bbcf76af90ef`。这是公开证书指纹，和 APK 文件哈希不同。Windows 驱动签名与 APK 签名分开管理。

## 代码从哪里看

1. [init.c](r9/init.c) 只接受 ACPI 校验通过、HVC、8 个启用 GICC、MPIDR 集合 0–7。其余情况回到 R4。这里未支持 2–7 核。八核在退出引导服务时检查映像、节范围和指令，失败则保持原路径。
2. [relay.S](r9/relay.S) 先发原调用。仅 CPU_ON64 对 CPU1–7 返回低 32 位 -2、入口有效且槽空闲时才用零 context 重试一次。每核一个 128 字节槽，保存入口和 X0。跳板只在转入目标前写标记。没有实现热插拔。独立实现，未引入 U-AVF 代码。
3. [merge9.py](merge9.py) 把适配模块与 R4 EFI 合并。[pack9.py](pack9.py) 同步更新 APK 内的 EFI 和 setup-esp.img。依赖固定的 R4 映像、ESP 偏移和 FAT 布局，换底包需重新核验。
4. [run9.py](run9.py) 模拟真实内核调用片段，替代 HVC、间接调用检查和 MPIDR，显式模拟物理与虚拟别名。不能覆盖真机缓存一致性、内核映射生命周期、SGI、定时器和 Windows 完整性检查。两个尾部空隙可用性是实机待核实的假设。修改内核版本时不要直接取消匹配条件。

## 接下来的一次测试

使用内置固件、8 核、5 GB、merge=1，关闭 Experimental CPU topology。保持 Triton 不变。先保留启动日志，再关虚拟机。以下命令在有 adb 的电脑上运行。

```bash
adb logcat -b all -d -s HyperWinDbg:V | python decode.py
```

按时间和进程区分旧记录。所有 marks 从 0 开始，日志为十六进制。

- marks[14] 为 1529a 或 101529a 表示已安装，后者命中内核动态重定位表的备选调用形式。R9a 保留了这条指令。两种目标位于 RVA 62e120 和 b00040。R9 的日志无法确认具体差异。
- 状态 4 时看 mismatches 和 first_word。先核对第一个不同的 RVA 和真实指令，再决定是否支持。状态 2/3 分别是映像和节不符，5/6 是空间占用，7 是 R4 前置条件不满足。
- relay_seen 表示经过重试且到达跳板的核。空集合可能是原调用成功、未重试或没有到达。即使看到七个标记，仍需在 Windows 任务管理器核对逻辑处理器数，并验证冷启动、关机和负载。
- 安装成功但仍报 0xA0 时，下一步分别记录原调用及重试返回值，再决定是否排查 SGI。不要同时更改 ACPI、GPU 和定时器。回归时覆盖装回同证书的 R4，切到单核。

提交测试反馈时附上版本、核心设置、最新 marks、蓝屏参数或桌面逻辑处理器数。不要公开完整系统日志、内核包或签名材料。
