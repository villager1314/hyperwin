# HyperWin Lab Test8 R10 · MT8799 / GenieZone

R10 在 R9a 上保留 CPU_ON 跳板和 R4 定时器处理，对八核 Windows 的核间中断改用原生显式目标列表。实测 iPA2575 能进入桌面，任务管理器显示 8 个逻辑处理器。仍有发热、空闲时宿主 vCPU 合计约 299% 和开始菜单偶发无响应的问题。尚未验证长期稳定性。

## 本地复现

在此目录使用 Linux x86_64、Python 3.12、GCC、UBSan、unzip 和 sha256sum。沿用 r9 子目录命名。自行准备以下输入，不要提交到 Git。

- input/HyperWin-Lab-Test8-R4.apk，脚本检查 SHA-256，上游 Test8 无法直接替代。
- input/kernel.zip，根目录包含测试盘导出的 ntoskrnl.exe，内核 10.0.26100.9457，PE 时间戳 409ce488。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
bash reproduce.sh
```

产物为 r9/unsigned.apk。签名和驱动约定见 [R9a 交接](../mtk-smp-r9a/README.md)。Windows 驱动保留原有上游测试签名。覆盖安装 dev.hyperwin.lab.timer5 需要维护者原有的 HyperWin Lab APK 签名。请勿提交密钥或密码。

## 原理与验证

参考 [U-AVF 作者公开的 IPI 实验](https://github.com/dt0-imsyu/U-AVF/blob/main/docs/WINDOWS_SMP_PSCI_BOUNDARY_2026-10-11.md)，独立实现。对匹配的内存映像检查调度、构建掩码、移除自身及 SGI 写入指令后，将 RVA 0x4809ec 的条件分支改为跳到 0x480a04，使用 Windows 自身的目标集合构建逻辑。未修改磁盘上的内核。仅在八核拓扑匹配时启用，未适配其他内核版本。

用磁盘副本测试，内置固件、8 核、5 GB、合并映射开启、Experimental CPU topology 关闭。HyperWinDbg 的 marks[14] 以十六进制显示，15210 或 1015210 表示安装成功，85210 或 1085210 表示 IPI 指令校验不符，两项重定向均未安装。marks[12] 的 a7a6a5a4a3a2a1 表示七个副核都到达跳板。模拟测试验证掩码构造，实际投递需真机确认。回退可覆盖安装同签名 R9a 并冷启动，单核对照使用 R4。
