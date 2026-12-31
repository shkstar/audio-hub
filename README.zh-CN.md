<h1 align="center">Audio Hub</h1>
<p align="center"><strong>一副耳机，三台电脑。</strong></p>

[English](README.md) · [Français](README.fr.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-Hant.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [Türkçe](README.tr.md) · [Español](README.es.md)

耳机一直连着 Ubuntu，就能同时听到 Windows 和 Linux 的声音，还能把耳机麦克风传给 Windows 或已配置的 Mac。换电脑时无需来回切换蓝牙。

**[安装指南](docs/SETUP.md)** · [首次使用与故障排除](docs/FIRST-RUN.md) · [Mac 与高级音频](docs/NATIVE.md)

| Ubuntu | Windows |
| :---: | :---: |
| <picture><source media="(prefers-color-scheme: dark)" srcset="docs/linux-dark.png"><img src="docs/linux.png" width="370" alt="Ubuntu · Audio Hub"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/windows-dark.png"><img src="docs/windows.png" width="370" alt="Windows · Audio Hub"></picture> |

<sub>截图使用模拟设备。面板跟随系统主题。</sub>

## 用同一副耳机通话、语音输入和听文章

- **在 Windows 开会。** 耳机保持连接 Ubuntu，在 **Listen on** 选择 **Ubuntu**，开启 **Playback**。会议应用的麦克风选 **Line 1**，确认显示 **Ubuntu → Windows 11** 后开启 **Microphone**，就能用同一副耳机听和说。

- **用语音回复消息（语音转文字）。** 在 Ubuntu 直接选耳机麦克风，Windows 选 **Line 1**，[已配置的 Mac](docs/NATIVE.md) 选 **BlackHole 16ch**（实验功能），再启动应用的语音输入。Audio Hub 一次只能将麦克风传给一台远程电脑。

- **听文档朗读（文字转语音）。** 使用应用的朗读功能，同一副耳机就能听到 Ubuntu 和 Windows 的声音。要听 Mac 的朗读，使用 **BlackHole 2ch** 和 **Advanced → Send to room**，再在 Ubuntu 开启 **Listen here**。无需开启麦克风。

## 选择在哪里收听

- **[Ubuntu](docs/SETUP.md#1-set-up-ubuntu)** · 连接耳机，混合本机和 Windows 的声音。
- **[Windows](docs/SETUP.md#2-set-up-windows)** · 共享桌面音频，或在应用中选择 **Line 1** 接收麦克风。
- **[macOS](docs/NATIVE.md)** · 控制已配对的电脑。可选 **BlackHole 16ch** 接收麦克风，尚未在 Mac 实机验证。

先在可信的局域网设置 Ubuntu 和 Windows。打开两边面板，开启 **Connection**，等待 **Connected**。在 **Headset** 选耳机，在 **Listen on** 选播放位置，然后开启 **Playback**。

> [!IMPORTANT]
> 点击 **Microphone** 会立即向所示设备共享。成功后，下次验证重连时自动恢复。关闭麦克风或点击 **Saved** 即可取消。更换耳机或播放位置也会清除记忆。

<details>
<summary>安装指南 · Ubuntu + Windows</summary>

先准备一台 Ubuntu 和一台位于同一局域网中的 Windows 电脑。先让 Linux 耳机本身正常工作。为两个桌面组件安装相同的修订版本。不要把两个本地设置文件提交到 Git。

### 要求

- 使用可信的直接 IPv4 局域网，最好是以太网。为主机和每个授权的客户端接口预留稳定地址。SSH 传输命令和计数器。JackTrip 在端口 4464 上传输**未加密的 UDP 音频**。不要将它暴露到公共网络，也不要从互联网转发该端口。
- Linux 桌面需要用户 systemd 会话、GTK 3、Python 3.10+、Pillow 9.1+ (python3-pil)、PyGObject、包含 JACK 和 PulseAudio兼容性的 PipeWire、WirePlumber、JackTrip、OpenSSH服务器、Bash、util-linux、iproute2、nftables、iptables 和 sudo。守护程序针对的 nftables 和 iptables 配置应类似示例。安装前请检查兼容性。
- Windows需要 Python 3.10+（包含 Tk）、Pillow 9.1+（`python -m pip install Pillow`）、Windows PowerShell 5.1、OpenSSH 客户端、支持 RtAudio 的 JackTrip，以及受信任的兼容 .NET Framework 的单程序集 NAudio DLL。脚本会在本地编译桥接器。请使用下面的自检验证兼容性。
- 使用上文所示端点名称的两个独立虚拟线缆。本例使用 VB-CABLE 和 Virtual Audio Cable Lite。请使用遵循各自许可证条款的官方软件包。本项目不捆绑驱动程序、二进制文件或第三方许可证。
- 两端使用 48 kHz、stereo PCM16 和每包 256 帧。Linux服务器会发送两份数据包以进行恢复。请检查网络是否能承载这些较大的数据报。返回桥接器需要此特定 JackTrip 数据包布局。

### 1. Ubuntu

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

### 2. Windows

1. 安装前置要求，并将两条线缆配置为 48 kHz立体声。将所需的 Windows 应用路由到 **CABLE Input**。在返回线缆上禁用设备监听。保持本地端口 4466 和 4467 空闲。
2. 为 Linux 桌面账户配置基于密钥的 SSH 别名。信任前请独立验证主机指纹。确认使用你的别名时 `ssh -o BatchMode=yes hub-host true`可以正常工作。
3. 将 `setup/windows.example.json`复制到 `scripts/local.json`。设置别名、相对于用户主目录的 Linux项目路径、服务器 IPv4，以及可信可执行文件和 DLL 的确切路径。在 `sources` 中使用 `Get-NetIPAddress -AddressFamily IPv4` 将本地 IPv4 地址映射到数字接口索引。客户端在启动前会检查所选的直接路由。它不会重写路由或 VPN 设置。
4. 测试桥接器并打开 **Audio Hub.cmd**。将项目保存在仅可信用户可写的私有目录中。

```powershell
powershell.exe -NoProfile -File .\scripts\ReturnBridge.ps1 -CheckOnly
```

</details>

**[其他设备](docs/SETUP.md#android-and-ipad)** · Android 可通过蓝牙传音频到 Ubuntu。iPad 和外出收听仍在探索阶段，目前没有手机应用。

> [!WARNING]
> JackTrip 使用未加密的 UDP 音频，仅限可信局域网，切勿转发音频端口。控制使用 SSH。请勿公开配置、密钥或日志。

## 建议与分享

欢迎反馈和改进。可免费使用、修改和分享。分发或提供服务时，须按同样条款免费公开相应源代码。禁止收费。

[Audio Hub Free Sharing License 1.0](LICENSE)

---

[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
