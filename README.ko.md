<h1 align="center">Audio Hub</h1>
<p align="center"><strong>헤드셋 하나로 컴퓨터 세 대를 사용하세요.</strong></p>

[English](README.md) · [Français](README.fr.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-Hant.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [Türkçe](README.tr.md) · [Español](README.es.md)

헤드셋을 Ubuntu에 연결해 두고 Windows와 Linux 소리를 함께 들으세요. 블루투스를 바꾸지 않고 마이크 소리를 Windows나 설정한 Mac으로 보낼 수 있습니다.

**[설치 안내](docs/SETUP.md)** · [첫 실행과 문제 해결](docs/FIRST-RUN.md) · [Mac 및 고급 오디오](docs/NATIVE.md)

| Ubuntu | Windows |
| :---: | :---: |
| <picture><source media="(prefers-color-scheme: dark)" srcset="docs/linux-dark.png"><img src="docs/linux.png" width="370" alt="Ubuntu · Audio Hub"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/windows-dark.png"><img src="docs/windows.png" width="370" alt="Windows · Audio Hub"></picture> |

<sub>화면은 가상 장치를 사용하며 시스템 테마를 따릅니다.</sub>

## 헤드셋 하나로 통화하고 받아쓰고 문서 듣기

- **Windows에서 회의에 참석하세요.** 헤드셋을 Ubuntu에 연결한 상태로 **Listen on** 에서 **Ubuntu** 를 선택하고 **Playback** 을 켭니다. 회의 앱의 마이크를 **Line 1** 로 설정한 뒤 **Ubuntu → Windows 11** 이 표시되면 **Microphone** 을 켭니다.

- **말로 답장을 작성하세요(음성을 텍스트로 변환).** Ubuntu에서는 헤드셋 마이크를, Windows에서는 **Line 1** 을, [설정된 Mac](docs/NATIVE.md)에서는 **BlackHole 16ch** 를 선택합니다(실험 기능). 앱에서 받아쓰기를 시작하세요. 마이크는 한 번에 원격 컴퓨터 한 대와만 공유할 수 있습니다.

- **문서를 들어 보세요(텍스트를 음성으로 변환).** 앱의 소리 내어 읽기 기능을 사용하면 Ubuntu와 Windows의 소리를 같은 헤드셋으로 들을 수 있습니다. Mac에서는 **BlackHole 2ch** 와 **Advanced → Send to room** 을 사용하고 Ubuntu에서 **Listen here** 를 켭니다. 마이크는 꺼 두세요.

## 재생 위치 선택

- **[Ubuntu](docs/SETUP.md#1-set-up-ubuntu)** · 헤드셋을 연결하고 로컬 소리와 Windows 소리를 섞습니다.
- **[Windows](docs/SETUP.md#2-set-up-windows)** · 시스템 소리를 공유하거나 앱에서 **Line 1** 을 마이크로 선택합니다.
- **[macOS](docs/NATIVE.md)** · 두 컴퓨터를 제어합니다. **BlackHole 16ch** 마이크 입력은 실제 Mac에서 검증하지 않았습니다.

신뢰할 수 있는 LAN에서 Ubuntu와 Windows를 설정합니다. 양쪽 패널을 열고 **Connection** 을 켠 뒤 **Connected** 를 기다립니다. **Headset** 과 **Listen on** 을 선택하고 **Playback** 을 켭니다.

> [!IMPORTANT]
> **Microphone** 을 누르면 표시된 대상으로 바로 공유됩니다. 성공하면 다음 연결을 확인한 뒤 자동으로 재개합니다. 마이크를 끄거나 **Saved** 를 누르면 취소됩니다. 헤드셋이나 재생 위치를 바꿔도 저장된 설정이 지워집니다.

<details>
<summary>설치 안내 · Ubuntu + Windows</summary>

같은 LAN에 Ubuntu와 Windows 컴퓨터를 준비합니다. 먼저 Linux 헤드셋이 단독으로 작동하는지 확인하세요. 두 데스크톱 구성 요소를 같은 리비전에서 설치하세요. 두 로컬 설정 파일은 Git에서 제외된 상태로 유지하세요.

### 요구 사항

- 신뢰할 수 있는 직접 IPv4 LAN을 사용하세요. 가능하면 이더넷을 권장합니다. 호스트와 승인된 각 클라이언트 인터페이스에 고정 주소를 예약하세요. SSH는 명령과 카운터를 전달합니다. JackTrip은 포트 4464에서 **암호화되지 않은 UDP 오디오**를 전달합니다. 공용 네트워크에 노출하지 말고 인터넷에서 해당 포트를 절대 포워딩하지 마세요.
- 사용자 systemd 세션, GTK 3, Python 3.10+, Pillow 9.1+ (python3-pil), PyGObject, JACK 및 PulseAudio 호환 기능이 있는 PipeWire, WirePlumber, JackTrip, OpenSSH 서버, Bash, util-linux, iproute2, nftables, iptables 및 sudo를 갖춘 Linux 데스크톱이 필요합니다. 가드는 예제와 같은 nftables 및 iptables 구성에 맞춰 설계되었습니다. 설치 전에 호환성을 검토하세요.
- Tk를 포함한 Python 3.10+, Pillow 9.1+ (`python -m pip install Pillow`), Windows PowerShell 5.1, OpenSSH 클라이언트, RtAudio 지원 JackTrip 및 신뢰할 수 있는 .NET Framework 호환 단일 어셈블리 NAudio DLL이 있는 Windows가 필요합니다. 스크립트는 브리지를 로컬로 컴파일합니다. 아래 자가 진단을 사용하여 호환성을 확인하세요.
- 위에 표시된 엔드포인트 이름을 사용하는 두 개의 독립 가상 케이블이 필요합니다. 예제는 VB-CABLE과 Virtual Audio Cable Lite를 사용합니다. 각 제품의 라이선스 조건에 따라 공식 패키지를 사용하세요. 드라이버, 바이너리 또는 타사 라이선스는 포함되지 않습니다.
- 양쪽 모두 48 kHz, stereo PCM16 및 패킷당 256 프레임을 사용합니다. Linux 서버는 복구를 위해 패킷 사본을 두 개 보냅니다. 네트워크가 더 큰 데이터그램을 전달하는지 확인하세요. 반환 브리지는 이 특정 JackTrip 패킷 레이아웃을 기대합니다.

### 1. Ubuntu

1. 프로젝트를 `~/audio-hub`에 배치합니다. 로그인한 사용자로 데스크톱 패널을 실행합니다. `setup/linux.example.json`을 `scripts/local.json`으로 복사하고 복사본을 편집합니다.
2. `pw-link -i`, `pw-link -o` 및 `pactl list short sinks`를 실행합니다. `bt`에는 포트 접미사가 없는 정확한 Bluetooth sink 이름을 설정합니다. `usb`에는 고유한 USB sink 접두사를 설정합니다. 사용하지 않는 예제 자리표시자는 그대로 둡니다. 예제는 FL 및 FR 스테레오 재생 포트와 대응하는 모노 캡처 포트를 기대합니다. 예상 LC3-SWB 핸즈프리 프로필을 노출하는 헤드셋에만 `swb`를 설정합니다. 각 클라이언트 IPv4 주소를 `peers`의 네트워크 레이블에 매핑합니다.
3. `setup/audiohub-guard`를 검토합니다. 관리자 권한으로 별도의 root 소유 사본을 `/usr/local/sbin/audiohub-guard`, mode 0755에 설치하고 고정된 IFACE, SERVER 및 PEERS 상수를 수정해야 합니다. PEERS는 허용된 클라이언트 주소로 구성된 Python 튜플입니다. 주소가 하나뿐이면 마지막 쉼표를 유지합니다. 저장소 템플릿은 빈 상태로 둡니다. 이 도우미는 직접 경로를 검증하고 수신기 포트에 대해 호스트 방화벽을 임시로 변경합니다.
4. 관리자는 `visudo`를 사용하여 다음 세 명령만 권한 부여할 수 있습니다. USER를 데스크톱 계정으로 바꾸세요. 도우미와 상위 디렉터리는 사용자가 쓰기할 수 없도록 보호하세요. 체크아웃이나 범용 셸에는 sudo 권한을 절대 부여하지 마세요.

```text
USER ALL=(root) NOPASSWD: /usr/local/sbin/audiohub-guard open, /usr/local/sbin/audiohub-guard status, /usr/local/sbin/audiohub-guard close
```

5. 주문형 사용자 유닛을 설치하고 패널을 시작합니다. 유닛은 로그인 시 비활성화된 상태로 유지됩니다. 프로젝트 위치가 바뀌면 ExecStart와 Windows 원격 폴더를 함께 조정합니다.

```sh
cd ~/audio-hub
mkdir -p ~/.config/systemd/user
install -m 0644 setup/audiohub-lan.service ~/.config/systemd/user/
systemctl --user daemon-reload
python3 tests/test_sync.py
python3 scripts/receiver-panel.py
```

### 2. Windows

1. 필수 구성 요소를 설치하고 두 케이블을 48 kHz 스테레오로 구성합니다. 원하는 Windows 앱을 **CABLE Input**으로 라우팅합니다. 반환 케이블에서 장치 모니터링을 비활성화합니다. 로컬 포트 4466 및 4467을 사용하지 않도록 유지합니다.
2. Linux 데스크톱 계정에 대한 키 기반 SSH 별칭을 구성합니다. 신뢰하기 전에 호스트 지문을 독립적으로 확인합니다. 별칭으로 `ssh -o BatchMode=yes hub-host true`가 작동하는지 확인합니다.
3. `setup/windows.example.json`을 `scripts/local.json`으로 복사합니다. 별칭, 사용자 홈을 기준으로 한 Linux 프로젝트 경로, 서버 IPv4 및 정확한 신뢰할 수 있는 실행 파일과 DLL 경로를 설정합니다. `Get-NetIPAddress -AddressFamily IPv4`를 사용하여 로컬 IPv4 주소를 `sources`의 숫자 인터페이스 인덱스에 매핑합니다. 클라이언트는 시작 전에 선택한 직접 경로를 확인합니다. 경로나 VPN 설정은 절대 다시 쓰지 않습니다.
4. 브리지를 테스트하고 **Audio Hub.cmd**를 엽니다. 신뢰된 사용자만 쓰기 가능한 개인 디렉터리에 프로젝트를 보관합니다.

```powershell
powershell.exe -NoProfile -File .\scripts\ReturnBridge.ps1 -CheckOnly
```

</details>

**[기타 장치](docs/SETUP.md#android-and-ipad)** · Android는 블루투스로 Ubuntu에 소리를 보낼 수 있습니다. iPad와 외부 청취는 검토 중입니다. 모바일 앱은 아직 없습니다.

> [!WARNING]
> JackTrip의 UDP 오디오는 암호화되지 않습니다. 신뢰할 수 있는 LAN에서만 사용하고 포트를 전달하지 마세요. 제어에는 SSH를 사용합니다. 설정, 키, 로그를 공개하지 마세요.

## 의견 및 공유

제안을 환영합니다. 사용, 수정, 공유는 무료로만 허용됩니다. 배포하거나 서비스로 제공할 때는 해당 소스 코드를 같은 조건으로 무료 공개해야 합니다.

[Audio Hub Free Sharing License 1.0](LICENSE)

---

[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
