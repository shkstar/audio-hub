<h1 align="center">Audio Hub</h1>
<p align="center"><strong>一副耳機，三部電腦。</strong></p>

[English](README.md) · [Français](README.fr.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-Hant.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [Türkçe](README.tr.md) · [Español](README.es.md)

耳機一直連著 Ubuntu，就能同時聽到 Windows 和 Linux 的聲音，也能將耳機咪高峰送到 Windows 或已設定的 Mac。我做 Audio Hub，是因為每次換電腦都要重新切換藍牙，實在很麻煩。

**[安裝指南](docs/SETUP.md)** · [首次使用與疑難排解](docs/FIRST-RUN.md) · [Mac 與進階音訊](docs/NATIVE.md)

| Ubuntu | Windows |
| :---: | :---: |
| <picture><source media="(prefers-color-scheme: dark)" srcset="docs/linux-dark.png"><img src="docs/linux.png" width="370" alt="Ubuntu · Audio Hub"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/windows-dark.png"><img src="docs/windows.png" width="370" alt="Windows · Audio Hub"></picture> |

<sub>畫面使用模擬裝置，控制台會跟隨系統切換深淺色。</sub>

## 用同一副耳機通話、語音輸入和聽文章

- **在 Windows 開會。** 耳機保持連接 Ubuntu，在 **Listen on** 選 **Ubuntu**，開啟 **Playback**。會議程式的咪高峰選 **Line 1**，確認畫面顯示 **Ubuntu → Windows 11** 後再開啟 **Microphone**，就能用同一副耳機聽和講。

- **用語音回覆訊息（語音轉文字）。** 在 Ubuntu 直接選耳機咪高峰，Windows 選 **Line 1**，[已設定的 Mac](docs/NATIVE.md) 選 **BlackHole 16ch**（實驗功能），再啟動應用程式的語音輸入。Audio Hub 一次只會將咪高峰傳到一部遠端電腦。

- **聽文件朗讀（文字轉語音）。** 使用應用程式的朗讀功能，同一副耳機就能聽到 Ubuntu 和 Windows 的聲音。要聽 Mac 的朗讀，請用 **BlackHole 2ch** 和 **Advanced → Send to room**，再在 Ubuntu 開啟 **Listen here**。全程毋須開咪。

## 選擇在哪裡聽

- **[Ubuntu](docs/SETUP.md#1-set-up-ubuntu)** · 連接耳機，將本機聲音和 Windows 播放的音訊混合。
- **[Windows](docs/SETUP.md#2-set-up-windows)** · 分享電腦聲音，或在應用程式選用 **Line 1** 接收耳機咪高峰。
- **[macOS](docs/NATIVE.md)** · 控制已配對的電腦。另裝 **BlackHole 16ch** 可接收咪高峰，尚待 Mac 實機驗證。

先在可信任的區域網絡設定 Ubuntu 和 Windows。打開兩邊控制台，開啟 **Connection**，等到顯示 **Connected**。在 **Headset** 選耳機，在 **Listen on** 選播放位置，再開啟 **Playback**。

> [!IMPORTANT]
> 按一下 **Microphone** 就會立即向畫面所示的裝置分享。成功後會記住這條路徑，下次確認重連時自動開咪。關咪或按 **Saved** 即可取消。更換耳機或播放位置亦會清除記憶。

<details>
<summary>安裝指南 · Ubuntu + Windows</summary>

先準備一台 Ubuntu 和一台位於相同 LAN 的 Windows 電腦。先讓 Linux 耳機單獨正常運作。安裝來自相同修訂版本的兩個桌面元件。請勿將本機設定檔加入 Git。

### 需求

- 可信任的直接 IPv4 LAN，最好使用乙太網。為主機和每個經授權的用戶端介面預留穩定位址。SSH 負責命令和計數器。JackTrip 透過 4464 端口傳輸**未加密的 UDP 音訊**。請勿在公共網絡上使用，也不要從互聯網轉發此端口。
- Linux 桌面需使用使用者 systemd 工作階段、GTK 3、Python 3.10+、Pillow 9.1+（python3-pil）、PyGObject、具備 JACK 和 PulseAudio 相容性的 PipeWire、WirePlumber、JackTrip、OpenSSH server、Bash、util-linux、iproute2、nftables、iptables 和 sudo。此保護程式針對的 nftables 和 iptables 設定類似範例中的設定。安裝前請檢查相容性。
- Windows 需包含 Python 3.10+（含 Tk）、Pillow 9.1+（`python -m pip install Pillow`）、Windows PowerShell 5.1、OpenSSH client、支援 RtAudio 的 JackTrip，以及受信任且相容 .NET Framework 的單組件 NAudio DLL。腳本會在本機編譯橋接器。請使用下方的自我測試驗證相容性。
- 兩條獨立的虛擬纜線，其端點名稱如上所示。本範例使用 VB-CABLE 和 Virtual Audio Cable Lite。請依照各自授權條款使用官方套件。本專案未附帶驅動程式、二進位檔或任何第三方授權。
- 雙方都使用 48 kHz、stereo PCM16 和 256 frames per packet。Linux 伺服器會傳送兩份封包副本以進行復原。請確認網絡可承載這些較大的資料報。return bridge 預期此特定 JackTrip 封包格式。

### 1. Ubuntu

1. 將專案放在 `~/audio-hub`。以登入使用者身分執行桌面面板。將 `setup/linux.example.json` 複製到 `scripts/local.json`，並編輯複本。
2. 執行 `pw-link -i`、`pw-link -o` 和 `pactl list short sinks`。將 `bt` 設為不含端口後綴的確切藍牙 sink 名稱。將 `usb` 設為唯一的 USB sink 前綴。保留未使用的範例佔位符。範例預期使用 FL 和 FR stereo playback ports，以及相對應的 mono capture port。只有在耳機公開預期的 LC3-SWB hands-free profile 時才設定 `swb`。在 `peers` 中將每個用戶端 IPv4 位址對應到網絡標籤。
3. 檢查 `setup/audiohub-guard`。管理員必須在 `/usr/local/sbin/audiohub-guard` 安裝另一份 root 擁有的複本，模式為 0755，並編輯固定的 IFACE、SERVER 和 PEERS 常數。PEERS 是允許的用戶端位址所組成的 Python tuple。若只有一個位址，請保留尾隨逗號。儲存庫範本請留空。此助手會驗證直接路由，並暫時修改接收器端口的主機防火牆。
4. 管理員可以使用 `visudo`，僅授權以下三個命令，並將 USER 替換為桌面帳戶。請保護助手及其上層目錄，使一般使用者無法寫入。切勿為 checkout 或通用 shell 授予 sudo。

```text
USER ALL=(root) NOPASSWD: /usr/local/sbin/audiohub-guard open, /usr/local/sbin/audiohub-guard status, /usr/local/sbin/audiohub-guard close
```

5. 安裝按需啟動的 user unit 並開啟面板。此 unit 在登入時保持停用。若專案移動位置，請同步調整 ExecStart 和 Windows remote folder。

```sh
cd ~/audio-hub
mkdir -p ~/.config/systemd/user
install -m 0644 setup/audiohub-lan.service ~/.config/systemd/user/
systemctl --user daemon-reload
python3 tests/test_sync.py
python3 scripts/receiver-panel.py
```

### 2. Windows

1. 安裝必要元件，並將兩條纜線設定為 48 kHz stereo。將所需的 Windows 應用程式路由到 **CABLE Input**。停用回傳纜線上的裝置監聽。保持本機端口 4466 和 4467 空閒。
2. 為 Linux 桌面帳戶設定以金鑰為基礎的 SSH alias。先獨立驗證主機指紋，再予以信任。確認帶別名的 `ssh -o BatchMode=yes hub-host true` 可以運作。
3. 將 `setup/windows.example.json` 複製到 `scripts/local.json`。設定 alias、相對於使用者主目錄的 Linux project path、server IPv4，以及精確且受信任的 executable 和 DLL paths。使用 `Get-NetIPAddress -AddressFamily IPv4` 將本機 IPv4 位址對應到 `sources` 中的數字介面索引。用戶端會在啟動前檢查選定的直接路由；它不會改寫路由或 VPN 設定。
4. 測試橋接器並開啟 **Audio Hub.cmd**。請將專案置於僅受信任使用者可寫入的私人目錄中。

```powershell
powershell.exe -NoProfile -File .\scripts\ReturnBridge.ps1 -CheckOnly
```

</details>

**[其他裝置](docs/SETUP.md#android-and-ipad)** · Android 可透過藍牙將聲音傳到 Ubuntu。iPad 和在外聆聽家中音訊仍屬探索階段，目前未有手機應用程式。

> [!WARNING]
> JackTrip 音訊使用未加密的 UDP，僅適用於可信任的區域網絡。請勿將音訊連接埠轉發至互聯網。控制指令經 SSH 傳送，請保密設定、金鑰和紀錄。

## 建議與分享

歡迎提出建議及修正。你可以免費使用、修改及分享程式碼。如公開發佈或提供服務，須按相同條款免費公開相應原始碼。禁止收費。

[Audio Hub Free Sharing License 1.0](LICENSE)

---

[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
