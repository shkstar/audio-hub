# Audio Hub

Readme: [English](README.md) · [Français](README.fr.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-Hant.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [Türkçe](README.tr.md) · [Español](README.es.md)

**Ubuntu 與 Windows 共用一副耳機。** 將耳機連接到 Ubuntu，便可在任一電腦上聽取應用程式的聲音，並在需要時與 Windows 分享耳機麥克風。

我在自己的桌面上建立了這套系統，因為每次切換電腦時都要重新設定藍牙連接，十分麻費。我正在分享這套可運作的設定，讓你可以重用、調整它，並告知它在你的硬件上的運作情況。依照[分享條款](LICENSE)，歡迎你免費以此為基礎進行開發。

[運作原理](#運作原理) · [自行組建](#自行組建) · [Android 與 iPad](#android-與-ipad) · [路線圖](#路線圖)

**[首次使用、疑難排解及可複製的 AI 助手指令（英文）](docs/FIRST-RUN.md)**

## 桌面控制

| Ubuntu server | Windows client |
| --- | --- |
| <picture><source media="(prefers-color-scheme: dark)" srcset="docs/linux-dark.png"><img src="docs/linux.png" width="370" alt="Ubuntu 接收器控制介面顯示播放已連接且麥克風已關閉"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/windows-dark.png"><img src="docs/windows.png" width="370" alt="Windows 用戶端控制介面顯示播放已連接且麥克風已關閉"></picture> |

控制面板會遵循每台電腦本身的外觀偏好設定。螢幕截圖使用模擬的裝置名稱和計數器。開啟 **Details** 可查看路由、接收器狀態和封包計數器。橙色的 **Live** 指示器表示耳機麥克風正在與 Windows 分享。

<details>
<summary>比較淺色與深色螢幕截圖</summary>

| Desktop | Light | Dark |
| --- | --- | --- |
| Ubuntu | <img src="docs/linux.png" width="290" alt="Ubuntu 淺色模式"> | <img src="docs/linux-dark.png" width="290" alt="Ubuntu 深色模式"> |
| Windows | <img src="docs/windows.png" width="290" alt="Windows 淺色模式"> | <img src="docs/windows-dark.png" width="290" alt="Windows 深色模式"> |

</details>

## 運作原理

**Ubuntu 是伺服器。** 透過藍牙或 USB 將耳機連接到 Ubuntu。Ubuntu 執行 JackTrip 接收器，並使用 PipeWire 將 Windows 傳入的聲音與 Linux 本機應用程式混合。Ubuntu 面板將此角色稱為 **Linux receiver**。

**Windows 是用戶端。** 它透過家用網絡啟動與 Ubuntu 的 JackTrip 連接。若要在耳機上聽取某個 Windows 應用程式的聲音，請選擇該應用程式輸出的 **CABLE Input**。若要透過耳機說話，請選擇 **Line 1** 作為該應用程式的麥克風。

```mermaid
flowchart LR
    W["Windows client"] -->|Playback| U["Ubuntu server"]
    U -->|Mixed sound| H["Headset"]
    H -->|Microphone| U
    U -->|Mic enabled| W
    A["Android phone"] -. Optional Bluetooth media .-> U
    L["Linux apps"] --> U
```

兩個面板透過 SSH 共用控制。JackTrip 透過獨立的 LAN 連接傳輸聲音。在 Windows 面板執行期間，任一桌面都可以要求建立連接。Ubuntu 伺服器無法啟動已關閉的 Windows 應用程式。

### 為什麼有兩條虛擬纜線

虛擬纜線在 Windows 內部的作用類似一條接駁線。應用程式從一端播放聲音，另一個應用程式從另一端讀取聲音。

| Path | Route | Reason |
| --- | --- | --- |
| Windows playback | App → **CABLE Input** → **CABLE Output** → JackTrip → Ubuntu | 用戶端需要錄音端點來讀取應用程式播放的內容。CABLE Output 傳輸桌面音訊。 |
| Headset microphone | Ubuntu → return bridge → **Line 1** playback → **Line 1** recording → Windows app | 第二條纜線使麥克風保持獨立。若選擇 CABLE Output 作為應用程式麥克風，可能會將桌面聲音傳入通話。 |

### 工具與替代方案

| Component used here | What it does | If you adapt the project |
| --- | --- | --- |
| [JackTrip](https://jacktrip.github.io/jacktrip/) 和 `pipewire-jack` | 雙向網絡音訊。JACK 相容層將接收器端口公開給 PipeWire。 | 不同的網絡傳輸方式需要新的封包讀取器、連接檢查和端口映射。 |
| [VB-CABLE](https://vb-audio.com/Cable/) | 提供 Windows 播放路徑。 | 若同時替換目前的輸入選擇，也可以使用回路擷取實作來取代此驅動程式。 |
| [Virtual Audio Cable Lite](https://vac.muzychenko.net/en/download.htm) | 建立獨立的 Line 1 麥克風路徑。供應商將 Lite 限制為不涉及收入來源的私人家用用途。 | 若用於其他用途，請查看供應商的完整版本或另外取得授權的第二條虛擬纜線。連接前請檢查端點名稱。 |
| [NAudio](https://github.com/naudio/NAudio) 和 WASAPI | Windows 橋接器會重新排序封包並將回傳內容渲染到 Line 1。這是在直接渲染聽到掉包後新增的。 | 不同的渲染後端需要相同的端點檢查和掉包測試。 |
| [PipeWire](https://pipewire.org/)、[WirePlumber](https://pipewire.pages.freedesktop.org/wireplumber/daemon/configuration/bluetooth.html) 和 [BlueZ](https://www.bluez.org/) | Linux 音訊圖、路由策略和藍牙連接。 | 若同時使用藍牙連接時出現斷續，可嘗試 USB 耳機或相容的 USB 耳機接收器。 |
| OpenSSH、Python、GTK、Tk 和 Pillow | 提供經驗證的控制和兩個桌面面板。 | 若建立另一個 UI，請將控制流量與音訊分開。 |

這些是此設定使用的元件。替代方案僅屬設計建議。目前的啟動器預期 `scripts/EnsureClient.ps1` 和 `scripts/ReturnBridge.cs` 中有特定的虛擬裝置名稱。更改端點時請同時更新兩者，並保持兩條路徑分離。

## 日常使用

在兩個桌面上開啟 Audio Hub。Windows 面板執行時，任一面板都可以開始或停止連接。面板會共用 Linux 路由狀態，無需登入工作。

| Control | What happens |
| --- | --- |
| Connection | 啟動受保護的接收器和 Windows 用戶端。只有在對端握手、LAN 封包活動和最新的 Windows 回傳報告都存在時，ON 才會啟用。 |
| Playback | 連接耳機並允許 Windows 音訊。OFF 會取消連接，並在同步後以靜音取代傳出的 PCM。連接會保持開啟。 |
| Microphone | 任一端按一下即可將耳機咪傳到 Windows。成功開咪後，同一副耳機重新連線並通過驗證時會自動開咪。關咪、切換耳機或更改 Listen on 即可取消。斷線時亦可按 Saved 取消。 |
| Headset | 兩端都能選擇偵測到的耳機。Auto 優先使用符合條件的 Linux 預設輸出。 |
| Close window | Windows 會將視窗收至系統匣。按一下圖示可還原，按右鍵選 **Exit** 可斷線並退出。Linux 會縮小視窗。播放繼續，從該視窗開啟的咪高峰會關閉。 |
| Disconnect and exit | 停止共用音訊工作階段，並在關閉檢查後退出該面板。另一個面板仍會保持可用。 |

**在播放私密內容前，請等待 OFF。** 控制項會定期輪詢。SYNCING 表示傳送者尚未確認播放變更。CHECKING 或 LINKED 表示路徑未經驗證。若要完全停止，請斷開連接。良好的封包計數本身不能保證語音清晰可懂。

## 自行組建

先準備一台 Ubuntu 和一台位於相同 LAN 的 Windows 電腦。先讓 Linux 耳機單獨正常運作。安裝來自相同修訂版本的兩個桌面元件。請勿將本機設定檔加入 Git。

### 需求

- 可信任的直接 IPv4 LAN，最好使用乙太網。為主機和每個經授權的用戶端介面預留穩定位址。SSH 負責命令和計數器。JackTrip 透過 4464 端口傳輸**未加密的 UDP 音訊**。請勿在公共網絡上使用，也不要從互聯網轉發此端口。
- Linux 桌面需使用使用者 systemd 工作階段、GTK 3、Python 3.10+、Pillow 9.1+（python3-pil）、PyGObject、具備 JACK 和 PulseAudio 相容性的 PipeWire、WirePlumber、JackTrip、OpenSSH server、Bash、util-linux、iproute2、nftables、iptables 和 sudo。此保護程式針對的 nftables 和 iptables 設定類似範例中的設定。安裝前請檢查相容性。
- Windows 需包含 Python 3.10+（含 Tk）、Pillow 9.1+（`python -m pip install Pillow`）、Windows PowerShell 5.1、OpenSSH client、支援 RtAudio 的 JackTrip，以及受信任且相容 .NET Framework 的單組件 NAudio DLL。腳本會在本機編譯橋接器。請使用下方的自我測試驗證相容性。
- 兩條獨立的虛擬纜線，其端點名稱如上所示。本範例使用 VB-CABLE 和 Virtual Audio Cable Lite。請依照各自授權條款使用官方套件。本專案未附帶驅動程式、二進位檔或任何第三方授權。
- 雙方都使用 48 kHz、stereo PCM16 和 256 frames per packet。Linux 伺服器會傳送兩份封包副本以進行復原。請確認網絡可承載這些較大的資料報。return bridge 預期此特定 JackTrip 封包格式。

### 1. 設定 Ubuntu 伺服器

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

### 2. 設定 Windows 用戶端

1. 安裝必要元件，並將兩條纜線設定為 48 kHz stereo。將所需的 Windows 應用程式路由到 **CABLE Input**。停用回傳纜線上的裝置監聽。保持本機端口 4466 和 4467 空閒。
2. 為 Linux 桌面帳戶設定以金鑰為基礎的 SSH alias。先獨立驗證主機指紋，再予以信任。確認帶別名的 `ssh -o BatchMode=yes hub-host true` 可以運作。
3. 將 `setup/windows.example.json` 複製到 `scripts/local.json`。設定 alias、相對於使用者主目錄的 Linux project path、server IPv4，以及精確且受信任的 executable 和 DLL paths。使用 `Get-NetIPAddress -AddressFamily IPv4` 將本機 IPv4 位址對應到 `sources` 中的數字介面索引。用戶端會在啟動前檢查選定的直接路由；它不會改寫路由或 VPN 設定。
4. 測試橋接器並開啟 **Audio Hub.cmd**。請將專案置於僅受信任使用者可寫入的私人目錄中。

```powershell
powershell.exe -NoProfile -File .\scripts\ReturnBridge.ps1 -CheckOnly
```

### 3. 檢查兩個方向

1. 開啟兩個面板。選擇 **Auto** 或所需耳機，然後開啟 **Connection**。等待 **Connected**，並在兩台電腦上查看 **Details**。
2. 麥克風關閉時，播放微弱的 Windows 音訊。先從 Ubuntu 再從 Windows 切換播放。確認聲音會跟隨兩個面板變更。
3. 停止播放，並選擇 **Line 1** 作為 Windows 應用程式的輸入。開啟麥克風，並檢查應用程式的輸入計量。再次關閉麥克風。避免啟用 Windows 裝置監聽。

## Android 與 iPad

### 在家使用 Android

使用手機的藍牙設定。此路徑獨立於 Windows 用戶端。本版本沒有 Audio Hub 行動應用程式或行動切換控制。

1. 將耳機連接到 Ubuntu，並在 Ubuntu Sound settings 中選擇耳機作為輸出和輸入。首次通話測試時，建議使用受支援的 USB 耳機接收器。
2. 開啟 Ubuntu Bluetooth settings，然後將手機與 Ubuntu 電腦配對。在兩台裝置上確認配對碼。
3. 在 Android 上，開啟 **Connected devices** 中的配對電腦設定。若有提供，請啟用 **Media audio**。低聲量播放內容並確認手機串流可透過 Linux 到達耳機。通話時，若可用，請啟用 **Phone audio**，並選擇該電腦作為通話的藍牙裝置。名稱和選項可能有所不同。請參閱 [Android Bluetooth help](https://support.google.com/android/answer/9769184?hl=en)。
4. 關閉 Windows 麥克風分享後，與同意參與的對方進行短暫測試通話。確認兩人都能聽到對方並分別檢查靜音設定。Ubuntu 必須具有適當的藍牙角色和音訊路由。新增手動連接前，請使用 `pw-link -l` 檢查連接。

**What worked here.** Android 音訊出現在 PipeWire 中。電話透過藍牙連接 Ubuntu，而耳機使用 USB 接收器時，雙向通話可以運作。在相同設定中，兩條連接都使用藍牙會導致通話音訊故障。重新連接和靜音行為仍需測試。桌面麥克風切換只控制 Windows 回傳。通話時請使用手機本身的靜音控制。

### iPad 和 Mac

iPad 可作為額外的媒體來源。如果 Ubuntu 公佈相容的藍牙音訊接收器，請嘗試透過 [Settings → Bluetooth on iPad](https://support.apple.com/en-gb/guide/ipad/ipad997da4cf/ipados) 配對。請在 Ubuntu 上檢查是否有傳入串流。使用相容的音訊轉接器作為實體線路輸入也是另一項可測試方案。iPad 音訊、通話和控制尚未測試。macOS 和 MacBook 支援亦尚未測試。

## 路線圖

**在家以外聆聽。** 未來的 Android listener 可透過行動數據或另一個 Wi-Fi 網絡接收 Ubuntu 伺服器的混合音訊。耳機會直接連接至手機。此構想是在不中儲存錄音的情況下進行即時聆聽。

- 從僅聆聽串流開始。讓擁有者選擇要分享哪些家用應用程式，並可由任一端停止工作階段。
- 要求明確的裝置授權、加密傳輸、撤銷機制和明顯的串流指示器。預設不要將麥克風納入混合音訊。
- 測試行動網絡頻寬變化、延遲、藍牙交接、電池用量，以及手機切換網絡後的自動復原。

這是一項提案。目前的用戶端會檢查直接 LAN 路由。請勿將目前的 JackTrip 端口公開到互聯網。

其他構想包括 iPad receiver、macOS client 和翻譯指南。請參閱[翻譯提示](docs/TRANSLATION-PROMPT.md)協助編寫文件。

## 疑難排解與移除

- Windows 等待中表示接收器已準備好接受用戶端。請檢查 Windows 面板、已設定的 SSH alias、音訊端點和直接 LAN 路由。不相關的 JackTrip 程序會阻止啟動。
- 使用 `systemctl --user status audiohub-lan.service` 和 `journalctl --user -u audiohub-lan.service` 檢查接收器錯誤。此服務執行 guard 和一個接收器。Windows 面板管理一個用戶端和一個 PowerShell bridge。麥克風也可能保留臨時 call-mode 串流和兩個 PipeWire 連接。
- Missing 和 recovered 計數器是針對回傳路徑。空觀察值表示封包到達時讀取佇列的次數，而非可聽見的掉包量。Trims 限制過多的佇列延遲。若要進行高品質藍牙播放，請保持麥克風關閉。
- 若視窗崩潰，重新開啟即可恢復工作階段。若 SSH 失敗，請使用 Linux 面板斷開連接。手動關閉時執行 `systemctl --user stop audiohub-lan.service`。異常退出後請檢查是否仍保留 guard；只有在接收器停止後才可關閉。
- 若要解除安裝，請先斷開連接、退出兩個面板，移除 user unit 並重新載入 user manager。確認防火牆已清理後，請管理員移除 helper permission 和已安裝的 helper。不再需要時可移除專案資料夾。

## 開發控制介面

兩個啟動器使用原生 GTK 和 Tk widgets。`scripts/presentation.py` 定義各列、圖示、狀態標籤、確認規則和關閉流程。`scripts/hub_ui.py` 管理控制通道。UI 測試使用模擬狀態，絕不連接音訊裝置。

```sh
python tests/test_presentation.py
python tests/preview.py preview.png
```

在 Linux 上使用 `python3` 和圖形工作階段或 `xvfb-run`。Windows preview helper 需要支援擷取個別視窗的 Pillow 版本。桌面面板本身不會擷取視窗。

## 意見與貢獻

歡迎提出建議、修正和硬件相容性報告。請分享你的作業系統、連接類型、預期情況及實際情況。分享螢幕截圖和日誌前，請移除可識別個人身份的詳細資料。可重現的小型測試尤其有幫助。

## 私隱與授權

請將機器專屬設定、SSH 金鑰、日誌和執行階段狀態保持私密。本專案會忽略本機設定和產生的成品。分享任何變更前，請檢查暫存檔案。橋接器會在記憶體中處理音訊。接收 Line 1 的應用程式各有自己的錄音和私隱設定。

此版本依[《Audio Hub Free Sharing License 1.0》](LICENSE)以 **source-available** 方式發布。你可以免費使用、修改和分享。不得出售、收取存取費用，或將其納入付費產品。若散佈某個版本或將其功能作為服務提供，則必須依相同條款免費公開相應的原始碼。完全私下保留的個人修改無需公開。

無須付費的條件不符合 [Open Source Definition](https://opensource.org/osd)。早期依 MIT 分發的副本保留原有條款。驅動程式和其他外部工具各有其獨立授權。

<br><br>
[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
