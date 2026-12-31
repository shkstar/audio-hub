# Audio Hub

Readme: [English](README.md) · [Français](README.fr.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-Hant.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [Türkçe](README.tr.md) · [Español](README.es.md)

**UbuntuとWindowsで使えるヘッドセット一台。**ヘッドセットをUbuntuに接続したまま、どちらのコンピューターでもアプリの音を聴き、必要なときだけヘッドセットのマイクをWindowsと共有できます。

コンピューターを切り替えるたびにBluetooth接続を変更する作業が邪魔だったため、自分のデスクで使うためにこの構成を作りました。動作確認済みの設定を公開するので、再利用したり、環境に合わせて調整したり、ご自身のハードウェアで動作した結果を教えていただけます。[共有条件](LICENSE)に従えば、無料で改良できます。

[仕組み](#仕組み) · [自分で構築する](#自分で構築する) · [AndroidとiPad](#androidとipad) · [ロードマップ](#ロードマップ)

**[トラブル対応とエージェント用の指示文（英語）](docs/FIRST-RUN.md)**

## デスクトップコントロール

| Ubuntuサーバー | Windowsクライアント |
| --- | --- |
| <picture><source media="(prefers-color-scheme: dark)" srcset="docs/linux-dark.png"><img src="docs/linux.png" width="370" alt="再生接続済みでマイクがオフのUbuntu受信機コントロール"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/windows-dark.png"><img src="docs/windows.png" width="370" alt="再生接続済みでマイクがオフのWindowsクライアントコントロール"></picture> |

パネルは各コンピューターの外観設定に合わせます。スクリーンショットには架空のデバイス名とカウンターを使用しています。**Details**を開くと、ルート、受信機の状態、パケットカウンターを確認できます。オレンジ色の**Live**インジケーターは、ヘッドセットのマイクがWindowsと共有されていることを示します。

<details>
<summary>ライトモードとダークモードのスクリーンショットを比較</summary>

| デスクトップ | ライト | ダーク |
| --- | --- | --- |
| Ubuntu | <img src="docs/linux.png" width="290" alt="Ubuntuライトモード"> | <img src="docs/linux-dark.png" width="290" alt="Ubuntuダークモード"> |
| Windows | <img src="docs/windows.png" width="290" alt="Windowsライトモード"> | <img src="docs/windows-dark.png" width="290" alt="Windowsダークモード"> |

</details>

## 仕組み

**Ubuntuがサーバーです。**ヘッドセットをBluetoothまたはUSBでUbuntuに接続します。UbuntuはJackTrip受信機を実行し、PipeWireでWindowsから届く音声とローカルLinuxアプリの音声をミックスします。Ubuntuパネルではこの役割を**Linux receiver**と呼びます。

**Windowsがクライアントです。**家庭内ネットワーク経由でUbuntuへのJackTrip接続を開始します。ヘッドセットで聴きたいWindowsアプリの出力として**CABLE Input**を選びます。ヘッドセット経由で話す場合は、そのアプリのマイクとして**Line 1**を選びます。

```mermaid
flowchart LR
    W["Windows client"] -->|Playback| U["Ubuntu server"]
    U -->|Mixed sound| H["Headset"]
    H -->|Microphone| U
    U -->|Mic enabled| W
    A["Android phone"] -. Optional Bluetooth media .-> U
    L["Linux apps"] --> U
```

両方のパネルはSSH経由で制御を共有します。JackTripは別のLAN接続で音声を伝送します。Windowsパネルの実行中はどちらのデスクトップからでも接続を要求できます。Ubuntuサーバーは閉じられているWindowsアプリを起動できません。

### 仮想ケーブルが2本必要な理由

仮想ケーブルはWindows内部のパッチケーブルのようなものです。アプリは一方の端に再生し、別のアプリが反対側の端から読み取ります。

| パス |経路 |理由 |
| --- | --- | --- |
| Windows再生 | アプリ → **CABLE Input** → **CABLE Output** → JackTrip → Ubuntu | クライアントは、アプリが再生する内容を読み取る録音エンドポイントが必要です。CABLE Outputはデスクトップ音声を伝送します。 |
|ヘッドセットマイク | Ubuntu → 復帰ブリッジ → **Line 1** 再生 → **Line 1** 録音 → Windowsアプリ | 2本目のケーブルはマイクを分離します。CABLE Outputをアプリのマイクに選ぶと、デスクトップ音声が通話に送られる場合があります。 |

### ツールと代替手段

|使用するコンポーネント |機能 |プロジェクトを改変する場合 |
| --- | --- | --- |
| [JackTrip](https://jacktrip.github.io/jacktrip/)と`pipewire-jack` | 双方向ネットワークオーディオ。JACK互換レイヤーが受信機ポートをPipeWireに公開します。 | 別のネットワーク転送には、新しいパケットリーダー、接続確認、ポートマッピングが必要です。 |
| [VB-CABLE](https://vb-audio.com/Cable/) | Windows再生経路を提供します。 | 現在の入力選択も置き換える場合、ループバックキャプチャ実装でこのドライバーを置き換えられます。 |
| [Virtual Audio Cable Lite](https://vac.muzychenko.net/en/download.htm) | 独立したLine 1マイク経路を作成します。ベンダーはLiteを収益目的ではない個人の家庭利用に限定しています。 | その他の用途では、ベンダーの完全版または別ライセンスの第2仮想ケーブルを確認してください。接続前にエンドポイント名を確認してください。 |
| [NAudio](https://github.com/naudio/NAudio)とWASAPI | Windowsブリッジはパケットを並べ替え、復帰音声をLine 1へレンダリングします。直接レンダリングで途切れが発生した後に追加されました。 | 別のレンダリングバックエンドにも同じエンドポイント確認と途切れテストが必要です。 |
| [PipeWire](https://pipewire.org/)、[WirePlumber](https://pipewire.pages.freedesktop.org/wireplumber/daemon/configuration/bluetooth.html)、[BlueZ](https://www.bluez.org/) | Linuxオーディオグラフ、ルーティングポリシー、Bluetooth接続。 | 同時Bluetooth接続が途切れる場合は、USBヘッドセットまたは互換USBヘッドセットレシーバーを試してください。 |
| OpenSSH、Python、GTK、Tk、Pillow |認証済みコントロールと2つのデスクトップパネル。 | 別のUIを作る場合は、制御トラフィックとオーディオを分離してください。 |

これらはこの構成で使用するコンポーネントです。代替案は設計上の提案です。現在のランチャーは、`scripts/EnsureClient.ps1`と`scripts/ReturnBridge.cs`で特定の仮想デバイス名を想定しています。エンドポイントを変更する場合は両方を更新し、2つの経路を分離してください。

## 日常の使い方

両方のデスクトップでAudio Hubを開きます。Windowsパネルの実行中は、どちらのパネルからでも接続を開始または停止できます。パネルはLinuxルーティング状態を共有します。ログインタスクは不要です。

|コントロール |動作 |
| --- | --- |
| Connection | 保護された受信機とWindowsクライアントを開始します。ONには相手のハンドシェイク、LANパケットの活動、新しいWindows復帰レポートが必要です。 |
| Playback |ヘッドセットをリンクし、Windowsオーディオを許可します。OFFではリンクを解除し、同期後に送出PCMを無音に置き換えます。接続は開いたままです。 |
| Microphone | どちらの端末からもワンクリックでマイクを Windows に共有できます。共有に成功すると、同じヘッドセットで再接続が確認されたときに自動で再開します。マイクをオフにするか、ヘッドセットまたは Listen on を変更すると解除されます。切断中は Saved をクリックして解除できます。 |
| Headset | どちらの端末からも検出されたヘッドセットを選べます。Autoは対応するLinuxの既定出力を優先します。 |
| Close window | Windowsでは通知領域に格納します。アイコンをクリックして復元、右クリックして **Exit** で切断・終了します。Linuxでは最小化します。再生は続き、このパネルで有効にしたマイクは解除されます。 |
| Disconnect and exit |共有オーディオセッションを停止し、シャットダウン確認後にそのパネルを終了します。もう一方のパネルは利用可能なままです。 |

**プライベートなコンテンツを再生する前にOFFになるまで待ってください。**コントロールは定期的に状態を確認します。SYNCINGは、送信側が再生変更をまだ確認していないことを意味します。CHECKINGまたはLINKEDは経路が未確認であることを意味します。完全停止には切断してください。パケット数が良好でも、音声が明瞭である保証はありません。

## 自分で構築する

同じLAN上のUbuntuとWindowsマシンから始めます。まずLinuxヘッドセット単独で動作させます。両方のデスクトップコンポーネントを同じリビジョンからインストールします。ローカル設定ファイル2つはGitに含めないでください。

### 要件

- 信頼できる直接IPv4 LANを使用してください。可能ならEthernetが望ましいです。ホストと許可された各クライアントインターフェイスに固定アドレスを予約してください。SSHはコマンドとカウンターを伝送します。JackTripはポート4464で**暗号化なしのUDPオーディオ**を伝送します。公開ネットワークから切り離し、インターネットからこのポートを転送しないでください。
- ユーザーsystemdセッション、GTK 3、Python 3.10以上、Pillow 9.1以上（python3-pil）、PyGObject、JACKおよびPulseAudio互換性を備えたPipeWire、WirePlumber、JackTrip、OpenSSHサーバー、Bash、util-linux、iproute2、nftables、iptables、sudoを備えたLinuxデスクトップが必要です。ガードは例と同様のnftablesとiptables構成を対象とします。インストール前に互換性を確認してください。
- Tkを含むPython 3.10以上、Pillow 9.1以上（`python -m pip install Pillow`）、Windows PowerShell 5.1、OpenSSHクライアント、RtAudio対応JackTrip、信頼できる.NET Framework互換の単一アセンブリNAudio DLLを備えたWindowsが必要です。スクリプトはブリッジをローカルでコンパイルします。以下の自己テストで互換性を確認してください。
- 上記のエンドポイント名を持つ独立した仮想ケーブル2本が必要です。例ではVB-CABLEとVirtual Audio Cable Liteを使用します。それぞれのライセンス条件に従って公式パッケージを使用してください。ドライバー、バイナリ、サードパーティライセンスは同梱されません。
- 両端とも48 kHz、stereo PCM16、パケットあたり256フレームを使用します。Linuxサーバーは回復用にパケットを2コピー送信します。ネットワークがこれらの大きなデータグラムを伝送できるか確認してください。復帰ブリッジはこの特定のJackTripパケットレイアウトを想定します。

### 1. Ubuntuサーバーを設定する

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

### 2. Windowsクライアントを設定する

1. 必要なソフトウェアをインストールし、両方のケーブルを48 kHzステレオに設定します。必要なWindowsアプリを**CABLE Input**へルーティングします。復帰ケーブルでデバイス監視を無効にします。ローカルポート4466と4467を空けておきます。
2. Linuxデスクトップアカウント用のキーベースSSHエイリアスを設定します。信頼する前にホストフィンガープリントを独立に確認します。エイリアスを使った`ssh -o BatchMode=yes hub-host true`が動作することを確認します。
3. `setup/windows.example.json`を`scripts/local.json`へコピーします。エイリアス、ユーザーのホームからの相対Linuxプロジェクトパス、サーバーIPv4、信頼できる実行ファイルとDLLの正確なパスを設定します。`Get-NetIPAddress -AddressFamily IPv4`を使って、ローカルIPv4アドレスを`sources`の数値インターフェイスインデックスへ対応付けます。クライアントは開始前に選択された直接ルートを確認します。ルートやVPN設定は変更しません。
4. ブリッジをテストし、**Audio Hub.cmd**を開きます。信頼できるユーザーだけが書き込み可能なプライベートディレクトリにプロジェクトを保持します。

```powershell
powershell.exe -NoProfile -File .\scripts\ReturnBridge.ps1 -CheckOnly
```

### 3. 双方向を確認する

1. 両方のパネルを開きます。**Auto**または希望のヘッドセットを選択し、**Connection**をオンにします。**Connected**になるまで待ち、両方のコンピューターで**Details**を確認します。
2. マイクをオフにして、小さな音量でWindowsオーディオを再生します。UbuntuとWindowsの順に再生を切り替えます。両方のパネルで音が追従することを確認します。
3. 再生を停止し、Windowsアプリの入力として**Line 1**を選びます。マイクをオンにして、アプリの入力メーターを確認します。マイクを再びオフにします。Windowsデバイス監視は有効にしないでください。

## AndroidとiPad

### 自宅でAndroidを使う

スマートフォンのBluetooth設定を使用します。この経路はWindowsクライアントとは独立しています。このリリースにはAudio Hubモバイルアプリやモバイル切り替え機能はありません。

1. ヘッドセットをUbuntuに接続し、Ubuntuのサウンド設定で出力と入力に選択します。最初の通話テストでは、サポートされているUSBヘッドセットレシーバーを使用するのがおすすめです。
2. UbuntuのBluetooth設定を開き、スマートフォンをUbuntuコンピューターとペアリングします。両方のデバイスでペアリングコードを確認します。
3. Androidで、**Connected devices**の下にあるペアリング済みコンピューターの設定を開きます。提示された場合は**Media audio**を有効にします。小さな音量で再生し、スマートフォンのストリームがLinux経由でヘッドセットに届くことを確認します。通話では、利用可能な場合は**Phone audio**を有効にし、通話のBluetoothデバイスとしてコンピューターを選択します。名前やオプションは異なる場合があります。[Android Bluetoothヘルプ](https://support.google.com/android/answer/9769184?hl=en)を参照してください。
4. Windowsマイク共有をオフにして、同意した相手と短いテスト通話を行います。双方が互いの声を聞けることを確認し、ミュートは個別に確認します。Ubuntuには適切なBluetoothロールとオーディオルーティングが必要です。手動でリンクを追加する前に、`pw-link -l`でリンクを確認してください。

**この環境で確認できたこと。**AndroidオーディオはPipeWireに表示されました。スマートフォンをBluetoothでUbuntuに接続し、ヘッドセットにUSBレシーバーを使った構成では双方向通話が動作しました。同じ構成で両方のリンクにBluetoothを使用すると通話オーディオが失敗しました。再接続とミュートの動作にはまだテストが必要です。デスクトップのマイクスイッチはWindows復帰だけを制御します。電話通話にはスマートフォン自身のミュートコントロールを使用してください。

### iPadとMac

iPadは追加のメディアソースとして利用できます。Ubuntuが互換Bluetoothオーディオレシーバーをアドバタイズしている場合は、[iPadの設定 → Bluetooth](https://support.apple.com/en-gb/guide/ipad/ipad997da4cf/ipados)からペアリングを試してください。Ubuntuで受信ストリームを確認します。互換オーディオアダプターを使った物理ライン入力も実験できます。iPadのオーディオ、通話、コントロールは未テストです。macOSとMacBookのサポートも未テストです。

## ロードマップ

**家の外で聴く。**将来のAndroidリスナーは、モバイルデータまたは別のWi-Fiネットワーク経由でUbuntuサーバーからミックスを受信できるかもしれません。その場合ヘッドセットはスマートフォンへ直接接続します。録音を保存せずにライブで聴くことが目的です。

- リスニング専用ストリームから始めます。所有者が共有する家庭用アプリを選び、どちらの端末からもセッションを停止できるようにします。
- 明示的なデバイス認証、暗号化転送、失効、目立つストリーミングインジケーターを要求します。既定ではマイクをミックスに含めません。
- モバイル帯域幅の変化、遅延、Bluetoothハンドオーバー、バッテリー使用量、スマートフォンのネットワーク変更後の自動復旧をテストします。

これは提案です。現在のクライアントは直接LANルートを確認します。現在のJackTripポートをインターネットに公開しないでください。

その他のアイデアにはiPadレシーバー、macOSクライアント、翻訳ガイドがあります。ドキュメント作成に役立てるには[翻訳プロンプト](docs/TRANSLATION-PROMPT.md)を参照してください。

## トラブルシューティングと削除

- Windows待ちとは、受信機がクライアントを受け入れられる状態であることを意味します。Windowsパネル、設定済みSSHエイリアス、オーディオエンドポイント、直接LANルートを確認してください。関係ないJackTripプロセスが起動を妨げる場合があります。
- 受信機エラーは`systemctl --user status audiohub-lan.service`と`journalctl --user -u audiohub-lan.service`で確認してください。サービスはガードと1つの受信機を実行します。Windowsパネルは1つのクライアントと1つのPowerShellブリッジを管理します。マイクは一時的な通話モードストリームと2つのPipeWireリンクを保持する場合があります。
- Missingとrecoveredカウンターは復帰経路を示します。空の観測値は、実際の途切れではなく、パケット到着時のキュー読み取り回数です。Trimsは過剰なキュー遅延を制限します。高品質なBluetooth再生ではマイクをオフにしてください。
- ウィンドウがクラッシュした場合は再度開いてセッションを復旧します。SSHが失敗した場合はLinuxパネルで切断します。手動シャットダウンは`systemctl --user stop audiohub-lan.service`を実行してください。異常終了後にガードが残っていないか確認します。受信機停止後にのみ閉じてください。
-アンインストールするには、切断し、両方のパネルを終了して、ユーザーユニットを削除し、ユーザーマネージャーを再読み込みします。ファイアウォールのクリーンアップを確認してから、管理者にヘルパー権限とインストール済みヘルパーの削除を依頼してください。不要になったプロジェクトフォルダーを削除します。

## コントロールの開発

2つのランチャーはネイティブGTKおよびTkウィジェットを使用します。`scripts/presentation.py`は行、アイコン、ステータスラベル、確認ルール、シャットダウンフローを定義します。`scripts/hub_ui.py`は制御チャネルを管理します。UIテストは合成状態を使用し、オーディオデバイスには接続しません。

```sh
python tests/test_presentation.py
python tests/preview.py preview.png
```

Linuxでは`python3`とグラフィカルセッション、または`xvfb-run`を使用します。Windowsプレビューヘルパーには個別ウィンドウをキャプチャできるPillowバージョンが必要です。デスクトップパネル自体はウィンドウをキャプチャしません。

## フィードバックとコントリビューション

提案、修正、ハードウェア互換性レポートを歓迎します。OS、接続方式、期待した動作、実際の動作を共有してください。スクリーンショットやログから個人を特定できる情報を削除してください。再現可能な小さなテストは特に役立ちます。

## プライバシーとライセンス

マシン固有の設定、SSHキー、ログ、実行時状態は非公開にしてください。このプロジェクトはローカル設定と生成された成果物を無視します。変更を共有する前にステージ済みファイルを確認してください。ブリッジはメモリ内でオーディオを処理します。Line 1を受け取るアプリには独自の録音設定とプライバシー設定があります。

このリリースは[Audio Hub Free Sharing License 1.0](LICENSE)に基づく**ソース公開**ソフトウェアです。無料で使用、変更、共有できます。販売したり、アクセス料金を請求したり、有料サービスに含めたりすることはできません。バージョンを配布する場合、または機能をサービスとして提供する場合は、対応するソースを同じ条件で無料公開してください。完全に非公開で保持する個人的な変更は公開不要です。

無償条件は[Open Source Definition](https://opensource.org/osd)の範囲外です。MITライセンスで配布された以前のコピーは元の条件を維持します。ドライバーやその他の外部ツールには別のライセンスがあります。

<br><br>
[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
