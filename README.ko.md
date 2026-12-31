# Audio Hub

Readme: [English](README.md) · [Français](README.fr.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-Hant.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [Türkçe](README.tr.md) · [Español](README.es.md)

**Ubuntu와 Windows를 위한 하나의 헤드셋입니다.** 헤드셋을 Ubuntu에 계속 연결하고, 두 컴퓨터의 앱 소리를 듣고, 필요할 때 헤드셋 마이크를 Windows와 공유하세요.

컴퓨터를 바꿀 때마다 Bluetooth 연결을 전환하는 일이 방해가 되어 제 책상에서 직접 사용할 목적으로 이 설정을 만들었습니다. 잘 작동하는 설정을 공유하므로 재사용하고 적응시키고, 여러분의 하드웨어에서 작동하는 방식과 작동하지 않는 방식에 대해 알려 주세요. [공유 조건](LICENSE)에 따라 무료로 활용하셔도 됩니다.

[작동 방식](#작동-방식) · [직접 구성하기](#직접-구성하기) · [Android와 iPad](#android와-ipad) · [로드맵](#로드맵)

**[문제 해결 및 에이전트 지침(영어)](docs/FIRST-RUN.md)**

## 데스크톱 컨트롤

| Ubuntu 서버 | Windows 클라이언트 |
| --- | --- |
| <picture><source media="(prefers-color-scheme: dark)" srcset="docs/linux-dark.png"><img src="docs/linux.png" width="370" alt="재생이 연결되고 마이크가 꺼진 Ubuntu 수신기 컨트롤"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/windows-dark.png"><img src="docs/windows.png" width="370" alt="재생이 연결되고 마이크가 꺼진 Windows 클라이언트 컨트롤"></picture> |

패널은 각 컴퓨터의 외관 설정을 따릅니다. 스크린샷에는 가상의 장치 이름과 카운터가 사용됩니다. **Details**를 열면 경로, 수신기 상태 및 패킷 카운터를 확인할 수 있습니다. 주황색 **Live** 표시기는 헤드셋 마이크가 Windows와 공유되고 있음을 뜻합니다.

<details>
<summary>밝은 화면과 어두운 화면 스크린샷 비교</summary>

| 데스크톱 | 밝은 화면 | 어두운 화면 |
| --- | --- | --- |
| Ubuntu | <img src="docs/linux.png" width="290" alt="Ubuntu 밝은 모드"> | <img src="docs/linux-dark.png" width="290" alt="Ubuntu 어두운 모드"> |
| Windows | <img src="docs/windows.png" width="290" alt="Windows 밝은 모드"> | <img src="docs/windows-dark.png" width="290" alt="Windows 어두운 모드"> |

</details>

## 작동 방식

**Ubuntu가 서버입니다.** Bluetooth 또는 USB로 Ubuntu에 헤드셋을 연결합니다. Ubuntu는 JackTrip 수신기를 실행하고 PipeWire를 사용하여 들어오는 Windows 소리와 로컬 Linux 앱을 혼합합니다. Ubuntu 패널은 이 역할을 **Linux receiver**라고 부릅니다.

**Windows가 클라이언트입니다.** 가정용 네트워크를 통해 Ubuntu로 JackTrip 연결을 시작합니다. 헤드셋에서 듣고 싶은 Windows 앱의 출력으로 **CABLE Input**을 선택합니다. 헤드셋 마이크로 말하려면 해당 앱의 마이크로 **Line 1**을 선택합니다.

```mermaid
flowchart LR
    W["Windows client"] -->|Playback| U["Ubuntu server"]
    U -->|Mixed sound| H["Headset"]
    H -->|Microphone| U
    U -->|Mic enabled| W
    A["Android phone"] -. Optional Bluetooth media .-> U
    L["Linux apps"] --> U
```

두 패널은 SSH를 통해 제어를 공유합니다. JackTrip은 별도의 LAN 연결을 통해 소리를 전달합니다. Windows 패널이 실행 중이면 어느 데스크톱에서든 연결을 요청할 수 있습니다. Ubuntu 서버는 닫혀 있는 Windows 앱을 실행할 수 없습니다.

### 가상 케이블이 두 개 필요한 이유

가상 케이블은 Windows 내부의 패치 케이블과 같은 역할을 합니다. 앱은 한쪽 끝으로 재생하고 다른 앱은 반대쪽 끝에서 읽습니다.

| 경로 | 라우팅 | 이유 |
| --- | --- | --- |
| Windows 재생 | 앱 → **CABLE Input** → **CABLE Output** → JackTrip → Ubuntu | 클라이언트는 앱이 재생하는 소리를 읽을 녹음 엔드포인트가 필요합니다. CABLE Output은 데스크톱 오디오를 전달합니다. |
| 헤드셋 마이크 | Ubuntu → 반환 브리지 → **Line 1** 재생 → **Line 1** 녹음 → Windows 앱 | 두 번째 케이블은 마이크를 분리된 상태로 유지합니다. 앱 마이크로 CABLE Output을 선택하면 데스크톱 소리가 통화로 전송될 수 있습니다. |

### 도구 및 대안

| 사용된 구성 요소 | 기능 | 프로젝트를 적용할 때 |
| --- | --- | --- |
| [JackTrip](https://jacktrip.github.io/jacktrip/) 및 `pipewire-jack` | 양방향 네트워크 오디오입니다. JACK 호환 계층은 수신기 포트를 PipeWire에 노출합니다. | 다른 네트워크 전송에는 새 패킷 리더, 연결 확인 및 포트 매핑이 필요합니다. |
| [VB-CABLE](https://vb-audio.com/Cable/) | Windows 재생 경로를 제공합니다. | 현재 입력 선택을 함께 교체한다면 루프백 캡처 구현으로 이 드라이버를 대체할 수 있습니다. |
| [Virtual Audio Cable Lite](https://vac.muzychenko.net/en/download.htm) | 독립적인 Line 1 마이크 경로를 생성합니다. 공급업체는 Lite를 수익 창출과 관련 없는 개인 가정용으로 제한합니다. | 그 외 용도에는 공급업체의 정식 버전 또는 별도로 라이선스된 두 번째 가상 케이블을 확인하세요. 연결 전에 엔드포인트 이름을 확인하세요. |
| [NAudio](https://github.com/naudio/NAudio) 및 WASAPI | Windows 브리지는 패킷 순서를 재정렬하고 Line 1로 반환 오디오를 렌더링합니다. 직접 렌더링에서 끊김을 경험한 후 추가되었습니다. | 다른 렌더링 백엔드에는 동일한 엔드포인트 확인과 끊김 테스트가 필요합니다. |
| [PipeWire](https://pipewire.org/), [WirePlumber](https://pipewire.pages.freedesktop.org/wireplumber/daemon/configuration/bluetooth.html) 및 [BlueZ](https://www.bluez.org/) | Linux 오디오 그래프, 라우팅 정책 및 Bluetooth 연결입니다. | Bluetooth 링크를 동시에 사용하면 끊김이 발생하므로 USB 헤드셋이나 호환되는 USB 헤드셋 수신기를 사용해 보세요. |
| OpenSSH, Python, GTK, Tk 및 Pillow | 인증된 컨트롤과 두 데스크톱 패널입니다. | 다른 UI를 구축할 경우 제어 트래픽을 오디오와 분리하세요. |

이들은 이 설정에 사용된 구성 요소입니다. 대안은 설계 제안입니다. 현재 런처는 `scripts/EnsureClient.ps1` 및 `scripts/ReturnBridge.cs`에서 특정 가상 장치 이름을 기대합니다. 엔드포인트를 변경할 때 두 파일 모두 업데이트하고 두 경로를 분리된 상태로 유지하세요.

## 일상적인 사용

두 데스크톱에서 Audio Hub를 엽니다. Windows 패널이 실행 중이면 어느 패널에서도 연결을 시작하거나 중지할 수 있습니다. 패널은 Linux 라우팅 상태를 공유합니다. 로그인 작업이 필요하지 않습니다.

| 컨트롤 | 동작 |
| --- | --- |
| Connection | 보호된 수신기와 Windows 클라이언트를 시작합니다. ON은 피어 핸드셰이크, LAN 패킷 활동 및 최신 Windows 반환 보고서를 요구합니다. |
| Playback | 헤드셋을 연결하고 Windows 오디오를 허용합니다. OFF는 연결을 해제하고 동기화 후 전송 PCM을 무음으로 교체합니다. 연결은 열린 상태로 유지됩니다. |
| Microphone | 어느 쪽에서든 한 번 클릭하면 마이크가 Windows로 공유됩니다. 공유에 성공한 후 같은 헤드셋으로 다시 연결되고 연결이 확인되면 자동으로 켜집니다. 마이크를 끄거나 헤드셋 또는 Listen on을 변경하면 취소됩니다. 연결이 끊겼을 때는 Saved를 클릭해 취소하세요. |
| Headset | 두 컴퓨터에서 감지된 헤드셋을 선택할 수 있습니다. Auto는 지원되는 Linux 기본 출력을 우선합니다. |
| Close window | Windows에서는 시스템 트레이에 숨깁니다. 아이콘을 클릭하면 복원되고 마우스 오른쪽 버튼으로 **Exit** 를 선택하면 연결을 끊고 종료합니다. Linux에서는 창을 최소화합니다. 재생은 계속되고 이 창에서 켠 마이크는 해제됩니다. |
| Disconnect and exit | 공유 오디오 세션을 중지하고 종료 확인 후 해당 패널을 종료합니다. 다른 패널은 계속 사용할 수 있습니다. |

**OFF가 되기 전까지는 개인 콘텐츠를 재생하지 마세요.** 컨트롤은 주기적으로 상태를 확인합니다. SYNCING은 송신자가 아직 재생 변경을 확인하지 않았음을 의미합니다. CHECKING 또는 LINKED는 경로가 검증되지 않았음을 의미합니다. 완전히 중지하려면 연결을 끊으세요. 패킷 수가 좋아도 말소리가 명확하다는 보장은 없습니다.

## 직접 구성하기

같은 LAN에 Ubuntu와 Windows 컴퓨터를 준비합니다. 먼저 Linux 헤드셋이 단독으로 작동하는지 확인하세요. 두 데스크톱 구성 요소를 같은 리비전에서 설치하세요. 두 로컬 설정 파일은 Git에서 제외된 상태로 유지하세요.

### 요구 사항

- 신뢰할 수 있는 직접 IPv4 LAN을 사용하세요. 가능하면 이더넷을 권장합니다. 호스트와 승인된 각 클라이언트 인터페이스에 고정 주소를 예약하세요. SSH는 명령과 카운터를 전달합니다. JackTrip은 포트 4464에서 **암호화되지 않은 UDP 오디오**를 전달합니다. 공용 네트워크에 노출하지 말고 인터넷에서 해당 포트를 절대 포워딩하지 마세요.
- 사용자 systemd 세션, GTK 3, Python 3.10+, Pillow 9.1+ (python3-pil), PyGObject, JACK 및 PulseAudio 호환 기능이 있는 PipeWire, WirePlumber, JackTrip, OpenSSH 서버, Bash, util-linux, iproute2, nftables, iptables 및 sudo를 갖춘 Linux 데스크톱이 필요합니다. 가드는 예제와 같은 nftables 및 iptables 구성에 맞춰 설계되었습니다. 설치 전에 호환성을 검토하세요.
- Tk를 포함한 Python 3.10+, Pillow 9.1+ (`python -m pip install Pillow`), Windows PowerShell 5.1, OpenSSH 클라이언트, RtAudio 지원 JackTrip 및 신뢰할 수 있는 .NET Framework 호환 단일 어셈블리 NAudio DLL이 있는 Windows가 필요합니다. 스크립트는 브리지를 로컬로 컴파일합니다. 아래 자가 진단을 사용하여 호환성을 확인하세요.
- 위에 표시된 엔드포인트 이름을 사용하는 두 개의 독립 가상 케이블이 필요합니다. 예제는 VB-CABLE과 Virtual Audio Cable Lite를 사용합니다. 각 제품의 라이선스 조건에 따라 공식 패키지를 사용하세요. 드라이버, 바이너리 또는 타사 라이선스는 포함되지 않습니다.
- 양쪽 모두 48 kHz, stereo PCM16 및 패킷당 256 프레임을 사용합니다. Linux 서버는 복구를 위해 패킷 사본을 두 개 보냅니다. 네트워크가 더 큰 데이터그램을 전달하는지 확인하세요. 반환 브리지는 이 특정 JackTrip 패킷 레이아웃을 기대합니다.

### 1. Ubuntu 서버 설정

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

### 2. Windows 클라이언트 설정

1. 필수 구성 요소를 설치하고 두 케이블을 48 kHz 스테레오로 구성합니다. 원하는 Windows 앱을 **CABLE Input**으로 라우팅합니다. 반환 케이블에서 장치 모니터링을 비활성화합니다. 로컬 포트 4466 및 4467을 사용하지 않도록 유지합니다.
2. Linux 데스크톱 계정에 대한 키 기반 SSH 별칭을 구성합니다. 신뢰하기 전에 호스트 지문을 독립적으로 확인합니다. 별칭으로 `ssh -o BatchMode=yes hub-host true`가 작동하는지 확인합니다.
3. `setup/windows.example.json`을 `scripts/local.json`으로 복사합니다. 별칭, 사용자 홈을 기준으로 한 Linux 프로젝트 경로, 서버 IPv4 및 정확한 신뢰할 수 있는 실행 파일과 DLL 경로를 설정합니다. `Get-NetIPAddress -AddressFamily IPv4`를 사용하여 로컬 IPv4 주소를 `sources`의 숫자 인터페이스 인덱스에 매핑합니다. 클라이언트는 시작 전에 선택한 직접 경로를 확인합니다. 경로나 VPN 설정은 절대 다시 쓰지 않습니다.
4. 브리지를 테스트하고 **Audio Hub.cmd**를 엽니다. 신뢰된 사용자만 쓰기 가능한 개인 디렉터리에 프로젝트를 보관합니다.

```powershell
powershell.exe -NoProfile -File .\scripts\ReturnBridge.ps1 -CheckOnly
```

### 3. 양방향 확인

1. 두 패널을 엽니다. **Auto** 또는 원하는 헤드셋을 선택한 다음 **Connection**을 켭니다. **Connected**를 기다리고 두 컴퓨터에서 **Details**를 확인합니다.
2. 마이크가 꺼진 상태에서 작은 Windows 오디오를 재생합니다. Ubuntu와 Windows에서 차례로 재생을 전환합니다. 소리가 두 패널을 따라가는지 확인합니다.
3. 재생을 멈추고 Windows 앱의 입력으로 **Line 1**을 선택합니다. 마이크를 켜고 앱의 입력 미터를 확인합니다. 마이크를 다시 끕니다. Windows 장치 모니터링은 활성화하지 마세요.

## Android와 iPad

### 집에서 사용하는 Android

전화의 Bluetooth 설정을 사용합니다. 이 경로는 Windows 클라이언트와 독립적입니다. 이 릴리스에는 Audio Hub 모바일 앱이나 모바일 전환 기능이 없습니다.

1. Ubuntu에 헤드셋을 연결하고 Ubuntu 사운드 설정에서 출력과 입력으로 선택합니다. 첫 통화 테스트에서는 지원되는 USB 헤드셋 수신기를 사용하는 것이 좋습니다.
2. Ubuntu Bluetooth 설정을 열고 전화기와 Ubuntu 컴퓨터를 페어링합니다. 두 장치에서 페어링 코드를 확인합니다.
3. Android에서 **Connected devices** 아래에 페어링된 컴퓨터 설정을 엽니다. 제공되면 **Media audio**를 활성화합니다. 작은 소리를 재생하고 전화기 스트림이 Linux를 통해 헤드셋에 도달하는지 확인합니다. 통화에는 사용 가능한 경우 **Phone audio**를 활성화하고 통화의 Bluetooth 장치로 컴퓨터를 선택합니다. 이름과 옵션은 다를 수 있습니다. [Android Bluetooth 도움말](https://support.google.com/android/answer/9769184?hl=en)을 참조하세요.
4. Windows 마이크 공유가 꺼진 상태에서 동의한 상대방과 짧은 테스트 통화를 합니다. 양측이 서로 들을 수 있는지 확인하고 음소거는 별도로 확인합니다. Ubuntu에는 적절한 Bluetooth 역할과 오디오 라우팅이 필요합니다. 수동으로 링크를 추가하기 전에 `pw-link -l`을 사용하여 링크를 검사하세요.

**여기서 작동한 방법.** Android 오디오가 PipeWire에 나타났습니다. 전화기를 Bluetooth로 Ubuntu에 연결하고 USB 수신기를 사용하는 헤드셋으로 양방향 통화가 작동했습니다. 두 링크 모두에서 Bluetooth를 사용하면 동일한 설정에서 통화 오디오 오류가 발생했습니다. 재연결 및 음소거 동작은 아직 테스트가 필요합니다. 데스크톱 마이크 스위치는 Windows 반환만 제어합니다. 전화 통화에는 전화기의 자체 음소거 컨트롤을 사용하세요.

### iPad 및 Mac

iPad는 추가 미디어 소스가 될 수 있습니다. Ubuntu가 호환 가능한 Bluetooth 오디오 수신기를 광고하는 경우 [iPad 설정 → Bluetooth](https://support.apple.com/en-gb/guide/ipad/ipad997da4cf/ipados)에서 페어링을 시도하세요. Ubuntu에서 들어오는 스트림을 확인합니다. 호환 가능한 오디오 어댑터를 사용한 물리적 라인 입력도 실험해 볼 수 있습니다. iPad 오디오, 통화 및 컨트롤은 테스트되지 않았습니다. macOS 및 MacBook 지원도 테스트되지 않았습니다.

## 로드맵

**집 밖에서 듣기.** 향후 Android 리스너가 모바일 데이터 또는 다른 Wi-Fi 네트워크를 통해 Ubuntu 서버의 혼합 오디오를 받을 수 있습니다. 이후 헤드셋은 전화기에 직접 연결됩니다. 아이디어는 녹음을 저장하지 않는 실시간 청취입니다.

- 듣기 전용 스트림으로 시작합니다. 소유자가 공유할 가정용 앱을 선택하고 양쪽 끝에서 세션을 중지할 수 있게 합니다.
- 명시적인 장치 인증, 암호화된 전송, 폐기 및 명확한 스트리밍 표시기를 요구합니다. 기본적으로 마이크는 혼합에 포함하지 않습니다.
- 모바일 대역폭 변화, 지연, Bluetooth 핸드오버, 배터리 사용량 및 전화기가 네트워크를 변경한 후 자동 복구를 테스트합니다.

이는 제안입니다. 현재 클라이언트는 직접 LAN 경로만 확인합니다. 현재 JackTrip 포트를 인터넷에 노출하지 마세요.

다른 아이디어로는 iPad 수신기, macOS 클라이언트 및 번역 가이드가 있습니다. 문서화에 도움이 필요하면 [번역 프롬프트](docs/TRANSLATION-PROMPT.md)를 참조하세요.

## 문제 해결 및 제거

- Windows를 기다리는 중이면 수신기가 클라이언트를 받을 준비가 된 것입니다. Windows 패널, 구성된 SSH 별칭, 오디오 엔드포인트 및 직접 LAN 경로를 확인하세요. 관련 없는 JackTrip 프로세스가 시작을 차단할 수 있습니다.
- 수신기 오류는 `systemctl --user status audiohub-lan.service` 및 `journalctl --user -u audiohub-lan.service`에서 확인합니다. 서비스는 가드와 수신기 하나를 실행합니다. Windows 패널은 클라이언트와 PowerShell 브리지 하나를 관리합니다. 마이크는 임시 통화 모드 스트림과 두 개의 PipeWire 링크를 유지할 수도 있습니다.
- Missing 및 recovered 카운터는 반환 경로를 나타냅니다. 빈 관측치는 실제 드롭아웃 측정이 아니라 패킷 도착 시 큐 읽기를 세는 것입니다. Trims는 과도한 큐 지연을 제한합니다. 고품질 Bluetooth 재생을 위해 마이크를 끈 상태로 유지하세요.
- 창이 충돌하면 다시 열어 세션을 복구합니다. SSH가 실패하면 Linux 패널을 사용하여 연결을 끊습니다. 수동 종료에는 `systemctl --user stop audiohub-lan.service`를 실행하세요. 비정상 종료 후 가드가 남아 있는지 확인합니다. 수신기가 멈춘 후에만 닫으세요.
- 제거하려면 연결을 끊고 두 패널을 종료한 다음 사용자 유닛을 제거하고 사용자 매니저를 다시 로드합니다. 방화벽 정리를 확인한 후 관리자에게 도우미 권한과 설치된 도우미를 제거하도록 요청하세요. 더 이상 필요하지 않으면 프로젝트 폴더를 제거합니다.

## 컨트롤 개발

두 런처는 기본 GTK 및 Tk 위젯을 사용합니다. `scripts/presentation.py`는 행, 아이콘, 상태 레이블, 확인 규칙 및 종료 흐름을 정의합니다. `scripts/hub_ui.py`는 제어 채널을 관리합니다. UI 테스트는 합성 상태를 사용하며 오디오 장치에 연결하지 않습니다.

```sh
python tests/test_presentation.py
python tests/preview.py preview.png
```

Linux에서는 `python3`와 그래픽 세션 또는 `xvfb-run`을 사용하세요. Windows 미리보기 도우미에는 개별 창을 캡처할 수 있는 Pillow 버전이 필요합니다. 데스크톱 패널 자체는 창을 캡처하지 않습니다.

## 피드백 및 기여

제안, 수정 및 하드웨어 호환성 보고를 환영합니다. OS, 연결 유형, 기대한 결과 및 실제 결과를 공유하세요. 스크린샷과 로그에서 식별 가능한 세부 정보를 제거하세요. 재현 가능한 작은 테스트가 특히 도움이 됩니다.

## 개인정보 보호 및 라이선스

컴퓨터별 설정, SSH 키, 로그 및 실행 상태는 비공개로 유지하세요. 프로젝트는 로컬 구성과 생성된 산출물을 Git에서 제외합니다. 변경 사항을 공유하기 전에 스테이지된 파일을 검토하세요. 브리지는 메모리에서 오디오를 처리합니다. Line 1을 받는 앱에는 자체 녹음 및 개인정보 보호 설정이 있습니다.

이 릴리스는 [Audio Hub Free Sharing License 1.0](LICENSE)에 따라 **소스 공개(source-available)** 상태입니다. 무료로 사용, 변경 및 공유할 수 있습니다. 판매하거나 액세스에 비용을 받거나 유료 제품에 포함할 수 없습니다. 버전을 배포하거나 기능을 서비스로 제공하는 경우, 해당 소스 코드를 동일한 조건에 따라 무료로 공개해야 합니다. 완전히 비공개로 유지되는 개인 변경에는 공개 의무가 없습니다.

무상 조건은 [Open Source Definition](https://opensource.org/osd)에 포함되지 않습니다. 이전에 MIT 라이선스로 배포된 사본은 기존 조건을 유지합니다. 드라이버 및 기타 외부 도구에는 별도의 라이선스가 적용됩니다.

<br><br>
[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
