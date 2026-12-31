# Audio Hub

Readme: [English](README.md) · [Français](README.fr.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-Hant.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [Türkçe](README.tr.md) · [Español](README.es.md)


**One headset for Ubuntu and Windows.** Leave the headset connected to Ubuntu, listen to apps on either computer and share the headset microphone with Windows when you need it.

I built this for my own desk because switching Bluetooth connections every time I changed computers got in the way. I’m sharing the working setup so you can reuse it, adapt it and tell me what works on your hardware. You’re welcome to build on it for free under the [sharing terms](LICENSE).

[How it works](#how-it-works) · [Build your own](#build-your-own) · [Android and iPad](#android-and-ipad) · [Roadmap](#roadmap)

**[First run, troubleshooting and a copyable prompt for your agent](docs/FIRST-RUN.md)**

## Desktop controls

| Ubuntu server | Windows client |
| --- | --- |
| <picture><source media="(prefers-color-scheme: dark)" srcset="docs/linux-dark.png"><img src="docs/linux.png" width="370" alt="Ubuntu receiver controls showing connected playback and microphone off"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/windows-dark.png"><img src="docs/windows.png" width="370" alt="Windows client controls showing connected playback and microphone off"></picture> |

The panels follow each computer’s own appearance preference. The screenshots use simulated device names and counters. Open **Details** to see the route, receiver state and packet counters. An orange **Live** indicator means the headset mic is being shared with Windows.

<details>
<summary>Compare light and dark screenshots</summary>

| Desktop | Light | Dark |
| --- | --- | --- |
| Ubuntu | <img src="docs/linux.png" width="290" alt="Ubuntu light mode"> | <img src="docs/linux-dark.png" width="290" alt="Ubuntu dark mode"> |
| Windows | <img src="docs/windows.png" width="290" alt="Windows light mode"> | <img src="docs/windows-dark.png" width="290" alt="Windows dark mode"> |

</details>

## How it works

**Ubuntu is the server.** Connect the headset to Ubuntu by Bluetooth or USB. Ubuntu runs a JackTrip receiver and uses PipeWire to mix incoming Windows sound with local Linux apps. The Ubuntu panel calls this role **Linux receiver**.

**Windows is the client.** It starts the JackTrip connection to Ubuntu over your home network. Leave your Windows apps on **Default**. Once Playback is active, the Windows panel switches the standard playback device to **CABLE Input**. Switching Playback off or disconnecting restores the previous speaker or headphones if still available. During a temporary verification failure, playback may go silent but the panel keeps the cable selected to avoid leaking sound through your speakers. If controls stay offline, select a local output manually. A manual change during playback takes priority. The separate communications and microphone defaults are left alone. Choose **Line 1** as that app’s microphone if you want to speak through the headset.

```mermaid
flowchart LR
    W["Windows client"] -->|Playback| U["Ubuntu server"]
    U -->|Mixed sound| H["Headset"]
    H -->|Microphone| U
    U -->|Mic enabled| W
    A["Android phone"] -. Optional Bluetooth media .-> U
    L["Linux apps"] --> U
```

The two panels share control through SSH. JackTrip carries the sound over a separate LAN connection. Either desktop can request a connection while the Windows panel is running. The Ubuntu server cannot launch a closed Windows app.

### Why there are two virtual cables

A virtual cable acts like a patch lead inside Windows. Apps play into one end and a different app reads the other end.

| Path | Route | Reason |
| --- | --- | --- |
| Windows playback | App → **CABLE Input** → **CABLE Output** → JackTrip → Ubuntu | The client needs a recording endpoint to read what an app plays. CABLE Output carries desktop audio. |
| Headset microphone | Ubuntu → return bridge → **Line 1** playback → **Line 1** recording → Windows app | The second cable keeps the microphone separate. Picking CABLE Output as the app microphone can send desktop sound into a call. |

### Tools and alternatives

| Component used here | What it does | If you adapt the project |
| --- | --- | --- |
| [JackTrip](https://jacktrip.github.io/jacktrip/) and `pipewire-jack` | Bidirectional network audio. The JACK compatibility layer exposes the receiver ports to PipeWire. | A different network transport needs a new packet reader, connection checks and port mapping. |
| [VB-CABLE](https://vb-audio.com/Cable/) | Provides the Windows playback path. | A loopback capture implementation could replace this driver if you also replace the current input selection. |
| [Virtual Audio Cable Lite](https://vac.muzychenko.net/en/download.htm) | Creates the independent Line 1 microphone path. The vendor limits Lite to private home use unrelated to generating income. | For other uses, check the vendor’s full version or a separately licensed second virtual cable. Check the endpoint names before connecting. |
| [NAudio](https://github.com/naudio/NAudio) and WASAPI | The Windows bridge reorders packets and renders the return to Line 1. This was added after hearing dropouts with direct rendering. | A different render backend needs the same endpoint checks and dropout tests. |
| [PipeWire](https://pipewire.org/), [WirePlumber](https://pipewire.pages.freedesktop.org/wireplumber/daemon/configuration/bluetooth.html) and [BlueZ](https://www.bluez.org/) | Linux audio graph, routing policy and Bluetooth connections. | Try a USB headset or a compatible USB headset receiver if simultaneous Bluetooth links break up. |
| OpenSSH, Python, GTK, Tk and Pillow | Authenticated controls and the two desktop panels. | Keep control traffic separate from audio if you build another UI. |

These are the components used for this setup. Alternatives are design suggestions. The current launcher expects particular virtual device names in `scripts/EnsureClient.ps1` and `scripts/ReturnBridge.cs`. Update both when changing endpoints and keep the two paths separate.

## Everyday use

Open Audio Hub on both desktops. Either panel can start or stop the connection while the Windows panel is running. The panels share the Linux routing state. No login task is required.

| Control | What happens |
| --- | --- |
| Connection | Starts the guarded receiver and the Windows client. ON requires the peer handshake, LAN packet activity and a fresh Windows return report. |
| Playback | Links the headset and permits Windows audio. OFF unlinks it and replaces the outgoing PCM with silence after synchronization. The connection stays open. |
| Microphone | One click on either desktop shares the headset mic with Windows. After a successful start, the mic resumes on a verified reconnect with the same headset. Turn it off, change headset or change Listen on to cancel. Click Saved while disconnected to cancel. |
| Headset | Choose a detected headset on either desktop. Auto prefers the Linux default when eligible. |
| Close window | Windows hides the panel in the system tray. Click its icon to reopen or right-click and choose **Exit** to disconnect and quit. Linux minimizes the window. Closing releases the mic opened here and keeps playback running. |
| Disconnect and exit | Stops the shared audio session and exits that panel after shutdown checks. The other panel stays available. |

**Wait for OFF before playing private content.** The controls poll periodically. SYNCING means the sender has yet to confirm the playback change. CHECKING or LINKED means the path is unverified. Disconnect for a full stop. A good packet count alone cannot guarantee intelligible speech.

## Build your own

Start with Ubuntu and one Windows machine on the same LAN. Get the Linux headset working on its own first. Install the two desktop components from the same revision. Keep both local settings files out of Git.

### Requirements

- A trusted direct IPv4 LAN, preferably Ethernet. Reserve stable addresses for the host and each authorized client interface. SSH carries commands and counters. JackTrip carries **unencrypted UDP audio** on port 4464. Keep it off public networks and never forward that port from the internet.
- Linux desktop with a user systemd session, GTK 3, Python 3.10+, Pillow 9.1+ (python3-pil), PyGObject, PipeWire with JACK and PulseAudio compatibility, WirePlumber, JackTrip, OpenSSH server, Bash, util-linux, iproute2, nftables, iptables and sudo. The guard targets an nftables and iptables configuration like the one used by the example. Review compatibility before installation.
- Windows with Python 3.10+ including Tk, Pillow 9.1+ (`python -m pip install Pillow`), Windows PowerShell 5.1, OpenSSH client, JackTrip with RtAudio support and a trusted .NET Framework compatible single-assembly NAudio DLL. The scripts compile the bridge locally. Verify compatibility using the self-test below.
- Two independent virtual cables with the endpoint names shown above. The example uses VB-CABLE and Virtual Audio Cable Lite. Use official packages under their own license terms. No drivers, binaries or third-party licenses are bundled.
- Both ends use 48 kHz, stereo PCM16 and 256 frames per packet. The Linux server sends two packet copies for recovery. Check that the network carries these larger datagrams. The return bridge expects this specific JackTrip packet layout.

### 1. Set up the Ubuntu server

1. Place the project at `~/audio-hub`. Run the desktop panel as the logged-in user. Copy `setup/linux.example.json` to `scripts/local.json` and edit the copy.
2. Run `pw-link -i`, `pw-link -o` and `pactl list short sinks`. Set `bt` to the exact Bluetooth sink name without its port suffix. Set `usb` to a unique USB sink prefix. Leave an unused example placeholder intact. The example expects stereo playback ports FL and FR and a matching mono capture port. Set `swb` only for a headset that exposes the expected LC3-SWB hands-free profile. Map each client IPv4 address to its network label in `peers`.
3. Review `setup/audiohub-guard`. An administrator must install a separate root-owned copy at `/usr/local/sbin/audiohub-guard`, mode 0755, and edit its fixed IFACE, SERVER and PEERS constants. PEERS is a Python tuple of permitted client addresses. Keep the trailing comma for one address. Leave the repository template blank. The helper validates direct routes and temporarily changes the host firewall for the receiver port.
4. An administrator can use `visudo` to authorize just the following three commands, replacing USER with the desktop account. Keep the helper and its parent directories protected from user writes. Never grant sudo for a checkout or general-purpose shell.

```text
USER ALL=(root) NOPASSWD: /usr/local/sbin/audiohub-guard open, /usr/local/sbin/audiohub-guard status, /usr/local/sbin/audiohub-guard close
```

5. Install the on-demand user unit and start the panel. The unit stays disabled at login. If the project moves, adjust ExecStart and the Windows remote folder together.

```sh
cd ~/audio-hub
mkdir -p ~/.config/systemd/user
install -m 0644 setup/audiohub-lan.service ~/.config/systemd/user/
systemctl --user daemon-reload
python3 tests/test_sync.py
python3 scripts/receiver-panel.py
```

### 2. Set up the Windows client

1. Install the prerequisites and configure both cables for stereo at 48 kHz. Choose your usual local speakers or headphones as the default output before connecting. Apps pinned to a specific endpoint ignore changes to the system default. Disable device monitoring on the return cable. Keep the local ports 4466 and 4467 free.
2. Configure a key-based SSH alias for the Linux desktop account. Verify the host fingerprint independently before trusting it. Confirm `ssh -o BatchMode=yes hub-host true` works with your alias.
3. Copy `setup/windows.example.json` to `scripts/local.json`. Set the alias, Linux project path relative to the user home, server IPv4 and exact trusted executable and DLL paths. Use `Get-NetIPAddress -AddressFamily IPv4` to map local IPv4 addresses to numeric interface indexes in `sources`. The client checks the selected direct route before starting. It never rewrites routes or VPN settings.
4. Test the bridge and open **Audio Hub.cmd**. Keep the project in a private directory writable only by trusted users.

```powershell
powershell.exe -NoProfile -File .\scripts\ReturnBridge.ps1 -CheckOnly
```

### 3. Check both directions

Both panels discover connected Ubuntu stereo outputs identified as headphones or headsets. Auto prefers the Ubuntu default when eligible. Changing the selection turns off microphone sharing and leaves it off. A matching mono capture port is required for microphone return. Keep the configured device names for optimized call mode.

1. Open both panels. Select **Auto** or the desired headset, then turn on **Connection**. Wait for **Connected** and check **Details** on both computers.
2. With the mic off, play quiet Windows audio. Toggle playback from Ubuntu and then from Windows. Confirm that the sound follows both panels.
3. Stop playback and select **Line 1** as a Windows app’s input. Turn on the microphone and check the app’s input meter. Switch the mic off again. Avoid enabling Windows device monitoring.

## Android and iPad

### Android at home

Use the phone’s Bluetooth settings. This path is independent of the Windows client. There is no Audio Hub mobile app or mobile toggle in this release.

1. Connect the headset to Ubuntu and select it for output and input in Ubuntu Sound settings. For a first call test, prefer a supported USB headset receiver.
2. Open Ubuntu Bluetooth settings, then pair the phone with the Ubuntu computer. Confirm the pairing code on both devices.
3. On Android, open the paired computer’s settings under **Connected devices**. Enable **Media audio** if offered. Play something quietly and check that the phone stream reaches the headset through Linux. For calls, enable **Phone audio** if available and choose the computer as the call’s Bluetooth device. Names and options vary. See [Android Bluetooth help](https://support.google.com/android/answer/9769184?hl=en).
4. With Windows mic sharing off, make a short test call with a consenting person. Confirm that both people can hear each other and check mute separately. Ubuntu needs the appropriate Bluetooth roles and audio routing. Use `pw-link -l` to inspect the links before adding any manually.

**What worked here.** Android audio appeared in PipeWire. A two-way call worked with the phone connected to Ubuntu over Bluetooth and the headset using its USB receiver. Using Bluetooth for both links caused call audio failures in the same setup. Reconnect and mute behavior still need testing. The desktop microphone switch controls the Windows return only. Use the phone’s own mute control for phone calls.

### iPad and Mac

An iPad is a possible additional media source. If Ubuntu advertises a compatible Bluetooth audio receiver, try pairing it from [Settings → Bluetooth on iPad](https://support.apple.com/en-gb/guide/ipad/ipad997da4cf/ipados). Check for an incoming stream on Ubuntu. A physical line input with a compatible audio adapter is another experiment. iPad audio, calls and controls are untested. macOS and MacBook support are also untested.

## Roadmap

**Listen away from home.** A future Android listener could receive a mix from the Ubuntu server over mobile data or another Wi-Fi network. The headset would then connect directly to the phone. The idea is live listening without storing a recording.

- Start with a listen-only stream. Let the owner choose which home apps are shared and stop the session from either end.
- Require explicit device authorization, encrypted transport, revocation and an obvious streaming indicator. Leave microphones out of the mix by default.
- Test mobile bandwidth changes, delay, Bluetooth handover, battery use and automatic recovery after the phone changes networks.

This is a proposal. Today’s client checks for a direct LAN route. Do not expose the current JackTrip port to the internet.

Other ideas include an iPad receiver, a macOS client and translated guides. See the [translation prompt](docs/TRANSLATION-PROMPT.md) to help with documentation.

## Troubleshooting and removal

- Windows automatic switching uses the undocumented IPolicyConfig interface. If switching fails, select your output manually. If the panel crashes while the cable is selected, reopen it to recover the saved output. Keep the local output-restore.json file private.

- Waiting for Windows means the receiver is ready for a client. Check the Windows panel, configured SSH alias, audio endpoints and direct LAN route. An unrelated JackTrip process blocks startup.
- Check `systemctl --user status audiohub-lan.service` and `journalctl --user -u audiohub-lan.service` for receiver errors. The service runs the guard and one receiver. The Windows panel manages one client and one PowerShell bridge. The mic can also hold a temporary call-mode stream and two PipeWire links.
- Missing and recovered counters refer to the return path. Empty observations count queue reads at packet arrival, not audible dropout measurements. Trims limit excess queued delay. Keep the microphone off for high-quality Bluetooth playback.
- If a window crashes, reopen it to recover the session. If SSH fails, use the Linux panel to disconnect. For manual shutdown run `systemctl --user stop audiohub-lan.service`. Check for a retained guard after an abnormal exit. Only close it after the receiver stops.
- To uninstall, disconnect, exit both panels, remove the user unit and reload the user manager. Have the administrator remove the helper permission and installed helper after confirming firewall cleanup. Remove the project folders when no longer needed.

## Developing the controls

The two launchers use native GTK and Tk widgets. `scripts/presentation.py` defines the rows, icons, status labels, confirmation rules and shutdown flow. `scripts/hub_ui.py` manages the control channel. The UI tests use synthetic states and never connect to audio devices.

```sh
python tests/test_presentation.py
python tests/preview.py preview.png
```

On Linux use `python3` and a graphical session or `xvfb-run`. The Windows preview helper needs a Pillow version that supports capturing an individual window. The desktop panel itself does not capture windows.

## Feedback and contributions

Suggestions, fixes and hardware compatibility reports are welcome. Share your OS, the type of connection, what you expected and what happened. Remove identifying details from screenshots and logs. A small reproducible test is especially helpful.

## Privacy and license

Keep machine-specific settings, SSH keys, logs and runtime state private. The project ignores local configuration and generated artifacts. Review staged files before sharing any changes. The bridge processes audio in memory. Apps receiving Line 1 have their own recording and privacy settings.

This release is **source-available** under the [Audio Hub Free Sharing License 1.0](LICENSE). You can use, change and share it free of charge. You may not sell it, charge for access or include it in a paid offering. If you distribute a version or offer its functionality as a service, publish the corresponding source for free under the same terms. Personal changes kept entirely private do not require publication.

The no-charge condition falls outside the [Open Source Definition](https://opensource.org/osd). Earlier copies distributed under MIT retain their original terms. Drivers and other external tools have separate licenses.

<br><br>
[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
