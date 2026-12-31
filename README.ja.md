<h1 align="center">Audio Hub</h1>
<p align="center"><strong>ヘッドセットは一つ、パソコンは3台。</strong></p>

[English](README.md) · [Français](README.fr.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-Hant.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [Türkçe](README.tr.md) · [Español](README.es.md)

Ubuntu に接続したまま Windows と Linux の音声を一緒に聴けます。Bluetooth を切り替えずに、マイクの音声を Windows または設定済みの Mac に送れます。

**[セットアップ](docs/SETUP.md)** · [初回起動とトラブル対処](docs/FIRST-RUN.md) · [Mac と詳細設定](docs/NATIVE.md)

| Ubuntu | Windows |
| :---: | :---: |
| <picture><source media="(prefers-color-scheme: dark)" srcset="docs/linux-dark.png"><img src="docs/linux.png" width="370" alt="Ubuntu · Audio Hub"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/windows-dark.png"><img src="docs/windows.png" width="370" alt="Windows · Audio Hub"></picture> |

<sub>画像は架空の機器を使用しています。パネルはシステムのテーマに従います。</sub>

## 通話も音声入力も読み上げも、一つのヘッドセットで

- **Windows で会議に参加する。** ヘッドセットは Ubuntu に接続したまま、**Listen on** で **Ubuntu** を選び、**Playback** をオンにします。会議アプリのマイクに **Line 1** を選び、**Ubuntu → Windows 11** と表示されたら **Microphone** をオンにします。

- **音声で返信を書く（音声認識）。** Ubuntu ではヘッドセットのマイク、Windows では **Line 1**、[設定済みの Mac](docs/NATIVE.md) では **BlackHole 16ch**（実験機能）を選び、アプリの音声入力を開始します。マイクを共有できる相手は一度に1台です。

- **文書を聴く（音声合成）。** アプリの読み上げ機能を使うと、Ubuntu と Windows の音声を同じヘッドセットで聴けます。Mac では **BlackHole 2ch** と **Advanced → Send to room** を使い、Ubuntu で **Listen here** をオンにします。マイクはオフのままで構いません。

## 再生先を選ぶ

- **[Ubuntu](docs/SETUP.md#1-set-up-ubuntu)** · ヘッドセットを接続し、ローカル音声と Windows の音声をミックスします。
- **[Windows](docs/SETUP.md#2-set-up-windows)** · デスクトップ音声を共有します。マイクを使うアプリでは **Line 1** を選びます。
- **[macOS](docs/NATIVE.md)** · 2台を操作できます。**BlackHole 16ch** を使うマイク入力は実機で未検証です。

信頼できる LAN で Ubuntu と Windows を設定します。両方のパネルを開き、**Connection** をオンにして **Connected** を待ちます。**Headset** と **Listen on** を選び、**Playback** をオンにします。

> [!IMPORTANT]
> **Microphone** を押すと表示先への共有がすぐに始まります。成功後は次回の接続確認時に自動で再開します。オフにするか **Saved** を押すと解除できます。ヘッドセットや再生先を変えても解除されます。

<details>
<summary>セットアップ · Ubuntu + Windows</summary>

同じLAN上のUbuntuとWindowsマシンから始めます。まずLinuxヘッドセット単独で動作させます。両方のデスクトップコンポーネントを同じリビジョンからインストールします。ローカル設定ファイル2つはGitに含めないでください。

### 要件

- 信頼できる直接IPv4 LANを使用してください。可能ならEthernetが望ましいです。ホストと許可された各クライアントインターフェイスに固定アドレスを予約してください。SSHはコマンドとカウンターを伝送します。JackTripはポート4464で**暗号化なしのUDPオーディオ**を伝送します。公開ネットワークから切り離し、インターネットからこのポートを転送しないでください。
- ユーザーsystemdセッション、GTK 3、Python 3.10以上、Pillow 9.1以上（python3-pil）、PyGObject、JACKおよびPulseAudio互換性を備えたPipeWire、WirePlumber、JackTrip、OpenSSHサーバー、Bash、util-linux、iproute2、nftables、iptables、sudoを備えたLinuxデスクトップが必要です。ガードは例と同様のnftablesとiptables構成を対象とします。インストール前に互換性を確認してください。
- Tkを含むPython 3.10以上、Pillow 9.1以上（`python -m pip install Pillow`）、Windows PowerShell 5.1、OpenSSHクライアント、RtAudio対応JackTrip、信頼できる.NET Framework互換の単一アセンブリNAudio DLLを備えたWindowsが必要です。スクリプトはブリッジをローカルでコンパイルします。以下の自己テストで互換性を確認してください。
- 上記のエンドポイント名を持つ独立した仮想ケーブル2本が必要です。例ではVB-CABLEとVirtual Audio Cable Liteを使用します。それぞれのライセンス条件に従って公式パッケージを使用してください。ドライバー、バイナリ、サードパーティライセンスは同梱されません。
- 両端とも48 kHz、stereo PCM16、パケットあたり256フレームを使用します。Linuxサーバーは回復用にパケットを2コピー送信します。ネットワークがこれらの大きなデータグラムを伝送できるか確認してください。復帰ブリッジはこの特定のJackTripパケットレイアウトを想定します。

### 1. Ubuntu

1. プロジェクトを`~/audio-hub`に配置します。ログイン中のユーザーとしてデスクトップパネルを実行します。`setup/linux.example.json`を`scripts/local.json`へコピーして編集します。
2. `pw-link -i`、`pw-link -o`、`pactl list short sinks`を実行します。`bt`にはポート接尾辞なしの正確なBluetooth sink名を設定します。`usb`には一意のUSB sink接頭辞を設定します。未使用の例プレースホルダーはそのまま残します。例ではステレオ再生ポートFLとFR、および対応するモノラル録音ポートを想定しています。期待するLC3-SWBハンズフリープロファイルを公開するヘッドセットだけに`swb`を設定します。各クライアントIPv4アドレスを`peers`のネットワークラベルへ対応付けます。
3. `setup/audiohub-guard`を確認します。管理者はroot所有の別コピーを`/usr/local/sbin/audiohub-guard`、mode 0755としてインストールし、固定のIFACE、SERVER、PEERS定数を編集する必要があります。PEERSは許可されたクライアントアドレスのPythonタプルです。アドレスが1つの場合は末尾のカンマを残してください。リポジトリのテンプレートは空のままにします。ヘルパーは直接ルートを検証し、受信機ポート用にホストファイアウォールを一時的に変更します。
4. 管理者は`visudo`を使って以下の3コマンドだけを許可できます。USERをデスクトップアカウントに置き換えてください。ヘルパーと親ディレクトリはユーザーによる書き込みから保護してください。チェックアウトや汎用シェルには絶対にsudoを付与しないでください。

```text
USER ALL=(root) NOPASSWD: /usr/local/sbin/audiohub-guard open, /usr/local/sbin/audiohub-guard status, /usr/local/sbin/audiohub-guard close
```

5. オンデマンドユーザーユニットをインストールしてパネルを開始します。ログイン時にユニットは無効のままです。プロジェクトを移動した場合は、ExecStartとWindowsリモートフォルダーを合わせて調整します。

```sh
cd ~/audio-hub
mkdir -p ~/.config/systemd/user
install -m 0644 setup/audiohub-lan.service ~/.config/systemd/user/
systemctl --user daemon-reload
python3 tests/test_sync.py
python3 scripts/receiver-panel.py
```

### 2. Windows

1. 必要なソフトウェアをインストールし、両方のケーブルを48 kHzステレオに設定します。必要なWindowsアプリを**CABLE Input**へルーティングします。復帰ケーブルでデバイス監視を無効にします。ローカルポート4466と4467を空けておきます。
2. Linuxデスクトップアカウント用のキーベースSSHエイリアスを設定します。信頼する前にホストフィンガープリントを独立に確認します。エイリアスを使った`ssh -o BatchMode=yes hub-host true`が動作することを確認します。
3. `setup/windows.example.json`を`scripts/local.json`へコピーします。エイリアス、ユーザーのホームからの相対Linuxプロジェクトパス、サーバーIPv4、信頼できる実行ファイルとDLLの正確なパスを設定します。`Get-NetIPAddress -AddressFamily IPv4`を使って、ローカルIPv4アドレスを`sources`の数値インターフェイスインデックスへ対応付けます。クライアントは開始前に選択された直接ルートを確認します。ルートやVPN設定は変更しません。
4. ブリッジをテストし、**Audio Hub.cmd**を開きます。信頼できるユーザーだけが書き込み可能なプライベートディレクトリにプロジェクトを保持します。

```powershell
powershell.exe -NoProfile -File .\scripts\ReturnBridge.ps1 -CheckOnly
```

</details>

**[その他の機器](docs/SETUP.md#android-and-ipad)** · Android から Ubuntu に Bluetooth で音声を送れます。iPad と外出先での再生は検討中です。モバイルアプリはまだありません。

> [!WARNING]
> JackTrip の UDP 音声は暗号化されません。信頼できる LAN 内で使い、ポート転送は行わないでください。操作には SSH を使います。設定、鍵、ログは公開しないでください。

## ご意見と共有

ご提案を歓迎します。利用、改変、共有は無償に限ります。配布やサービス提供時には対応するソースコードを同じ条件で無償公開してください。

[Audio Hub Free Sharing License 1.0](LICENSE)

---

[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
