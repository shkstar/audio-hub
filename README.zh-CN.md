# Audio Hub

Readme：[English](README.md) · [Français](README.fr.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-Hant.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [Türkçe](README.tr.md) · [Español](README.es.md)

**一副耳机同时用于 Ubuntu 和 Windows。** 让耳机始终连接到 Ubuntu，可以在任一电脑上聆听应用音频，并在需要时与 Windows 共享耳机麦克风。

我为自己的办公桌创建了此方案，因为每次切换电脑都要重新切换蓝牙连接，实在很麻烦。我分享这套可用的配置，希望你能复用、调整，并告诉我它在你的硬件上是否有效。你可以根据[共享条款](LICENSE)免费使用和改进它。

[工作原理](#工作原理) · [自行构建](#自行构建) · [Android 和 iPad](#android-和-ipad) · [路线图](#路线图)

**[首次使用、故障排查和可复制的智能体提示词（英文）](docs/FIRST-RUN.md)**

## 桌面控件

| Ubuntu 服务器 | Windows 客户端 |
| --- | --- |
| <picture><source media="(prefers-color-scheme: dark)" srcset="docs/linux-dark.png"><img src="docs/linux.png" width="370" alt="Ubuntu 接收器控件显示播放已连接且麦克风关闭"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/windows-dark.png"><img src="docs/windows.png" width="370" alt="Windows 客户端控件显示播放已连接且麦克风关闭"></picture> |

面板会遵循各自电脑的外观偏好。截图使用的是模拟设备名称和计数器。打开 **Details** 可以查看路由、接收器状态和数据包计数器。橙色 **Live** 指示器表示耳机麦克风正在与 Windows 共享。

<details>
<summary>比较浅色和深色截图</summary>

| 桌面 |浅色 | 深色 |
| --- | --- | --- |
| Ubuntu | <img src="docs/linux.png" width="290" alt="Ubuntu 浅色模式"> | <img src="docs/linux-dark.png" width="290" alt="Ubuntu 深色模式"> |
| Windows | <img src="docs/windows.png" width="290" alt="Windows 浅色模式"> | <img src="docs/windows-dark.png" width="290" alt="Windows 深色模式"> |

</details>

## 工作原理

**Ubuntu 是服务器。**通过蓝牙或 USB 将耳机连接到 Ubuntu。Ubuntu运行 JackTrip 接收器，并使用 PipeWire 将收到的 Windows 音频与本地 Linux 应用混合。Ubuntu 面板将此角色称为 **Linux receiver**。

**Windows 是客户端。**它通过家庭网络启动到 Ubuntu 的 JackTrip 连接。选择 **CABLE Input** 作为你希望在耳机中听到的 Windows 应用的输出。如果想通过耳机讲话，请选择 **Line 1** 作为该应用的麦克风。

```mermaid
flowchart LR
    W["Windows client"] -->|Playback| U["Ubuntu server"]
    U -->|Mixed sound| H["Headset"]
    H -->|Microphone| U
    U -->|Mic enabled| W
    A["Android phone"] -. Optional Bluetooth media .-> U
    L["Linux apps"] --> U
```

两个面板通过 SSH 共享控制。JackTrip通过独立的局域网连接传输声音。在 Windows 面板运行时，任一桌面都可以请求连接。Ubuntu服务器无法启动已经关闭的 Windows 应用。

### 为什么需要两条虚拟线缆

虚拟线缆就像 Windows 内部的接线。一端由应用播放，另一端由另一个应用读取。

| 路径 | 路由 | 原因 |
| --- | --- | --- |
| Windows 播放 | 应用 → **CABLE Input** → **CABLE Output** → JackTrip → Ubuntu | 客户端需要一个录音端点来读取应用播放的内容。CABLE Output 用于传输桌面音频。 |
| 耳机麦克风 | Ubuntu → 返回桥接 → **Line 1** 播放 → **Line 1** 录音 → Windows 应用 | 第二条线缆将麦克风与其他音频隔离。将 CABLE Output 作为应用麦克风可能会把桌面声音送入通话。 |

### 工具与替代方案

| 此处使用的组件 | 功能 | 适配此项目时 |
| --- | --- | --- |
| [JackTrip](https://jacktrip.github.io/jacktrip/) 和 `pipewire-jack` | 双向网络音频。JACK兼容层将接收器端口暴露给 PipeWire。 | 不同的网络传输需要新的包读取器、连接检查和端口映射。 |
| [VB-CABLE](https://vb-audio.com/Cable/) | 提供 Windows 播放路径。 | 如果你同时替换当前输入选择，可以使用回环捕获实现来替代此驱动程序。 |
| [Virtual Audio Cable Lite](https://vac.muzychenko.net/en/download.htm) | 创建独立的 Line 1 麦克风路径。供应商将 Lite 限制为与收入无关的家庭私人使用。 | 其他用途请检查供应商的完整版本或另行获得许可的第二条虚拟线缆。连接前请检查端点名称。 |
| [NAudio](https://github.com/naudio/NAudio) 和 WASAPI | Windows 桥接器会重新排列数据包并将返回音频渲染到 Line 1。它是在直接渲染出现丢音后添加的。 | 不同的渲染后端需要相同的端点检查和丢音测试。 |
| [PipeWire](https://pipewire.org/)、[WirePlumber](https://pipewire.pages.freedesktop.org/wireplumber/daemon/configuration/bluetooth.html) 和 [BlueZ](https://www.bluez.org/) | Linux 音频图、路由策略和蓝牙连接。 | 如果同时进行的蓝牙连接会中断，请尝试 USB 耳机或兼容的 USB耳机接收器。 |
| OpenSSH、Python、GTK、Tk 和 Pillow | 认证控制和两个桌面面板。 | 如果你构建其他 UI，请让控制流量与音频分开。 |

以上是此配置使用的组件。替代方案是设计建议。当前启动器在 `scripts/EnsureClient.ps1` 和 `scripts/ReturnBridge.cs` 中预期特定的虚拟设备名称。更改端点时请同时更新这两个文件，并保持两条路径分离。

## 日常使用

在两台桌面上打开 Audio Hub。在 Windows 面板运行时，任一面板都可以启动或停止连接。面板共享 Linux 路由状态，无需登录任务。

| 控件 | 发生的操作 |
| --- | --- |
| Connection | 启动受保护的接收器和 Windows 客户端。ON 需要对端握手、局域网数据包活动和新的 Windows 返回报告。 |
| Playback | 连接耳机并允许 Windows 音频。OFF 会取消连接，并在同步后用静音替换传出的 PCM。连接保持打开。 |
| Microphone | 任一端单击即可将耳机麦克风发送至 Windows。成功开启后，同一耳机重新连接并通过验证时会自动开启。关闭麦克风、切换耳机或更改 Listen on 即可取消。断线时可单击 Saved 取消。 |
| Headset | 任一端都能选择检测到的耳机。Auto 优先使用符合条件的 Linux 默认输出。 |
| Close window | Windows 会将窗口隐藏到系统托盘。单击图标可还原，右键选择 **Exit** 可断开并退出。Linux 会最小化窗口。播放继续，此窗口开启的麦克风会关闭。 |
| Disconnect and exit | 停止共享音频会话，并在关闭检查后退出该面板。另一个面板仍然可用。 |

**播放私人内容前请等待 OFF。**控件会定期轮询。SYNCING 表示发送方尚未确认播放更改。CHECKING 或 LINKED 表示路径未验证。断开连接可实现完全停止。良好的数据包计数本身不能保证语音清晰可辨。

## 自行构建

先准备一台 Ubuntu 和一台位于同一局域网中的 Windows 电脑。先让 Linux 耳机本身正常工作。为两个桌面组件安装相同的修订版本。不要把两个本地设置文件提交到 Git。

### 要求

- 使用可信的直接 IPv4 局域网，最好是以太网。为主机和每个授权的客户端接口预留稳定地址。SSH 传输命令和计数器。JackTrip 在端口 4464 上传输**未加密的 UDP 音频**。不要将它暴露到公共网络，也不要从互联网转发该端口。
- Linux 桌面需要用户 systemd 会话、GTK 3、Python 3.10+、Pillow 9.1+ (python3-pil)、PyGObject、包含 JACK 和 PulseAudio兼容性的 PipeWire、WirePlumber、JackTrip、OpenSSH服务器、Bash、util-linux、iproute2、nftables、iptables 和 sudo。守护程序针对的 nftables 和 iptables 配置应类似示例。安装前请检查兼容性。
- Windows需要 Python 3.10+（包含 Tk）、Pillow 9.1+（`python -m pip install Pillow`）、Windows PowerShell 5.1、OpenSSH 客户端、支持 RtAudio 的 JackTrip，以及受信任的兼容 .NET Framework 的单程序集 NAudio DLL。脚本会在本地编译桥接器。请使用下面的自检验证兼容性。
- 使用上文所示端点名称的两个独立虚拟线缆。本例使用 VB-CABLE 和 Virtual Audio Cable Lite。请使用遵循各自许可证条款的官方软件包。本项目不捆绑驱动程序、二进制文件或第三方许可证。
- 两端使用 48 kHz、stereo PCM16 和每包 256 帧。Linux服务器会发送两份数据包以进行恢复。请检查网络是否能承载这些较大的数据报。返回桥接器需要此特定 JackTrip 数据包布局。

### 1. 设置 Ubuntu 服务器

1. 将项目放在 `~/audio-hub`。以登录用户运行桌面面板。将 `setup/linux.example.json` 复制为 `scripts/local.json`，并编辑副本。
2. 运行 `pw-link -i`、`pw-link -o` 和 `pactl list short sinks`。将 `bt` 设置为不含端口后缀的确切蓝牙 sink 名称。将 `usb` 设置为唯一的 USB sink 前缀。保留未使用的示例占位符。示例需要 FL 和 FR立体声播放端口以及匹配的单声道采集端口。仅对公开预期 LC3-SWB免提配置的耳机设置 `swb`。在 `peers` 中将每个客户端 IPv4 地址映射到网络标签。
3. 检查 `setup/audiohub-guard`。管理员必须将一份单独的、属于 root 的副本安装到 `/usr/local/sbin/audiohub-guard`，权限设为 0755，并编辑固定的 IFACE、SERVER 和 PEERS 常量。PEERS 是一个包含允许客户端地址的 Python 元组。单个地址时保留末尾逗号。仓库模板保留为空。该助手会验证直接路由，并临时修改主机防火墙以开放接收器端口。
4. 管理员可以使用 `visudo`仅授权以下三个命令，并将 USER替换为桌面账户。保护助手及其父目录，防止用户写入。切勿为检出目录或通用 shell 授予 sudo。
  
```text
USER ALL=(root) NOPASSWD: /usr/local/sbin/audiohub-guard open, /usr/local/sbin/audiohub-guard status, /usr/local/sbin/audiohub-guard close
```

5. 安装按需用户单元并启动面板。该单元在登录时保持禁用。如果项目移动，请同时调整 ExecStart 和 Windows远程目录。

```sh
cd ~/audio-hub
mkdir -p ~/.config/systemd/user
install -m 0644 setup/audiohub-lan.service ~/.config/systemd/user/
systemctl --user daemon-reload
python3 tests/test_sync.py
python3 scripts/receiver-panel.py
```

### 2. 设置 Windows 客户端

1. 安装前置要求，并将两条线缆配置为 48 kHz立体声。将所需的 Windows 应用路由到 **CABLE Input**。在返回线缆上禁用设备监听。保持本地端口 4466 和 4467 空闲。
2. 为 Linux 桌面账户配置基于密钥的 SSH 别名。信任前请独立验证主机指纹。确认使用你的别名时 `ssh -o BatchMode=yes hub-host true`可以正常工作。
3. 将 `setup/windows.example.json`复制到 `scripts/local.json`。设置别名、相对于用户主目录的 Linux项目路径、服务器 IPv4，以及可信可执行文件和 DLL 的确切路径。在 `sources` 中使用 `Get-NetIPAddress -AddressFamily IPv4` 将本地 IPv4 地址映射到数字接口索引。客户端在启动前会检查所选的直接路由。它不会重写路由或 VPN 设置。
4. 测试桥接器并打开 **Audio Hub.cmd**。将项目保存在仅可信用户可写的私有目录中。

```powershell
powershell.exe -NoProfile -File .\scripts\ReturnBridge.ps1 -CheckOnly
```

### 3. 检查双向通信

1. 打开两个面板。选择 **Auto** 或所需耳机，然后打开 **Connection**。等待 **Connected**，并在两台电脑上检查 **Details**。
2. 麦克风关闭时播放低音量的 Windows 音频。分别从 Ubuntu 和 Windows 切换播放。确认声音会跟随两个面板。
3. 停止播放，并选择 **Line 1**作为 Windows 应用的输入。打开麦克风，并检查应用的输入音量计。再次关闭麦克风。避免启用 Windows 设备监听。

## Android 和 iPad

### 家中使用 Android

使用手机的蓝牙设置。此路径独立于 Windows 客户端。本版本没有 Audio Hub 移动应用或移动切换控件。

1. 将耳机连接到 Ubuntu，并在 Ubuntu 声音设置中选择它作为输出和输入。首次通话测试时，建议使用受支持的 USB 耳机接收器。
2. 打开 Ubuntu 蓝牙设置，然后将手机与 Ubuntu电脑配对。在两个设备上确认配对码。
3. 在 Android 上，打开**已连接设备**下配对电脑的设置。如果提供了该选项，请启用**媒体音频**。低音量播放内容，并检查手机音频流是否通过 Linux 到达耳机。如需通话，请在可用时启用**通话音频**，并选择该电脑作为通话的蓝牙设备。名称和选项可能有所不同。请参阅 [Android 蓝牙帮助](https://support.google.com/android/answer/9769184?hl=en)。
4. 在 Windows 麦克风共享关闭的情况下，与一位知情并同意的人员进行简短测试通话。确认双方都能听到对方，并分别检查静音状态。Ubuntu需要相应的蓝牙角色和音频路由。在手动添加任何链接之前，请使用 `pw-link -l`检查链接。

**此处有效的方法。** Android 音频出现在 PipeWire 中。在该设置中，手机通过蓝牙连接到 Ubuntu，耳机使用 USB 接收器时，双向通话可正常工作。在相同设置中，对两条链路都使用蓝牙会导致通话音频故障。重连和静音行为仍需测试。桌面麦克风开关只控制 Windows 返回通道。请使用手机自己的静音控件进行电话通话。

### iPad 和 Mac

iPad 可以作为额外的媒体源。如果 Ubuntu 宣告了兼容的蓝牙音频接收器，请在 [iPad 设置 → 蓝牙](https://support.apple.com/en-gb/guide/ipad/ipad997da4cf/ipados)中尝试配对。检查 Ubuntu 是否收到输入流。使用兼容音频适配器的物理线路输入是另一项可尝试的方案。iPad 音频、通话和控件尚未测试。macOS 和 MacBook 支持也尚未测试。

## 路线图

**在家以外收听。**未来的 Android 收听端可以通过移动数据或另一个 Wi-Fi 网络接收 Ubuntu服务器的混合音频。届时耳机会直接连接到手机。该设想是在不保存录音的情况下实时收听。

- 从仅收听流开始。让所有者选择要共享哪些家庭应用，并允许任一端停止会话。
- 要求明确的设备授权、加密传输、撤销机制和醒目的传输指示器。默认情况下不将麦克风混入音频。
- 测试移动网络带宽变化、延迟、蓝牙切换、电池使用，以及手机切换网络后是否能自动恢复。

这是一个提案。当前客户端只检查直接局域网路由。不要将当前 JackTrip端口暴露到互联网。

其他想法包括 iPad接收器、macOS 客户端和翻译指南。请参阅[翻译提示](docs/TRANSLATION-PROMPT.md)，协助完善文档。

## 故障排除和卸载

- 等待 Windows 表示接收器已准备好接受客户端。请检查 Windows 面板、已配置的 SSH 别名、音频端点和直接局域网路由。不相关的 JackTrip进程会阻止启动。
- 使用 `systemctl --user status audiohub-lan.service` 和 `journalctl --user -u audiohub-lan.service`检查接收器错误。该服务运行守护程序和一个接收器。Windows 面板管理一个客户端和一个 PowerShell 桥接器。麦克风还可能保留临时通话模式流和两个 PipeWire 链接。
- Missing 和 recovered 计数器指的是返回路径。空观测值统计的是数据包到达时读取队列的次数，而不是可听丢包的测量。Trims限制过多排队延迟。高质量蓝牙播放时请关闭麦克风。
- 如果窗口崩溃，请重新打开以恢复会话。如果 SSH失败，请使用 Linux 面板断开连接。手动关闭时运行 `systemctl --user stop audiohub-lan.service`。检查异常退出后是否保留了守护程序。只有接收器停止后才关闭它。
- 卸载时，请断开连接、退出两个面板、删除用户单元并重新加载用户管理器。确认防火墙清理后，请让管理员删除助手权限和已安装的助手。不再需要时删除项目目录。

## 开发控件

两个启动器使用原生 GTK 和 Tk 小部件。`scripts/presentation.py`定义行、图标、状态标签、确认规则和关闭流程。`scripts/hub_ui.py`管理控制通道。UI 测试使用合成状态，且不会连接到音频设备。

```sh
python tests/test_presentation.py
python tests/preview.py preview.png
```

Linux 上使用 `python3` 和图形会话或 `xvfb-run`。Windows预览助手需要支持捕获单个窗口的 Pillow版本。桌面面板本身不会捕获窗口。

## 反馈和贡献

欢迎提出建议、修复意见和硬件兼容性报告。请分享你的操作系统、连接类型、预期情况和实际情况。删除截图和日志中的身份识别信息。一个可复现的小测试尤其有帮助。

## 隐私和许可证

请妥善保管机器特定设置、SSH 密钥、日志和运行时状态。项目会忽略本地配置和生成的产物。在分享任何更改之前，请检查暂存文件。桥接器会在内存中处理音频。接收 Line 1 的应用有自己的录制和隐私设置。

此版本根据 [Audio Hub Free Sharing License 1.0](LICENSE) 为**源代码可用软件**。你可以免费使用、修改和共享。不得出售、对访问收费或将其包含在付费产品中。如果你分发某个版本或以服务形式提供其功能，则必须以相同条款免费发布对应源代码。完全私下保留的个人修改无需发布。

免费条件不属于 [Open Source Definition](https://opensource.org/osd)。早期根据 MIT分发的副本保留其原始条款。驱动程序和其他外部工具适用单独的许可证。

<br><br>
[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
