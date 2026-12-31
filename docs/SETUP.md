# Set up Audio Hub

[Overview](../README.md) · [Requirements](#requirements) · [Ubuntu](#1-set-up-ubuntu) · [Windows](#2-set-up-windows) · [Mac](NATIVE.md) · [First run](FIRST-RUN.md)

The everyday setup pairs Ubuntu and Windows on a trusted LAN. Ubuntu keeps the headset connected. Windows sends playback audio and receives the headset microphone over a separate path. You can add a Mac to control that session and optionally receive the microphone. Keep every desktop on the same revision.

## Why there are two virtual cables

A virtual cable acts like a patch lead inside Windows. Apps play into one end and a different app reads the other end.

| Path | Route | Reason |
| --- | --- | --- |
| Windows playback | App → **CABLE Input** → **CABLE Output** → JackTrip → Ubuntu | JackTrip needs a recording endpoint to read what an app plays. CABLE Output carries desktop audio. |
| Headset microphone | Ubuntu → return bridge → **Line 1** playback → **Line 1** recording → Windows app | The second cable keeps the microphone separate. Picking CABLE Output as the app microphone can send desktop sound into a call. |

### Tools and alternatives

| Component used here | What it does | If you adapt the project |
| --- | --- | --- |
| [JackTrip](https://jacktrip.github.io/jacktrip/) and `pipewire-jack` | Bidirectional network audio. The JACK compatibility layer exposes the receiver ports to PipeWire. | A different network transport needs a new packet reader, connection checks and port mapping. |
| [VB-CABLE](https://vb-audio.com/Cable/) | Provides the Windows playback path. | A loopback capture implementation could replace this driver if you also replace the current input selection. |
| [Virtual Audio Cable Lite](https://vac.muzychenko.net/en/download.htm) | Creates the independent Line 1 microphone path. The vendor limits Lite to private home use unrelated to generating income. | For other uses, check the vendor’s full version or a separately licensed second virtual cable. Check the endpoint names before connecting. |
| [NAudio](https://github.com/naudio/NAudio) and WASAPI | The Windows bridge reorders packets and renders the return to Line 1. This was added after hearing dropouts with direct rendering. | A different render backend needs the same endpoint checks and dropout tests. |
| [PipeWire](https://pipewire.org/), [WirePlumber](https://pipewire.pages.freedesktop.org/wireplumber/daemon/configuration/bluetooth.html) and [BlueZ](https://www.bluez.org/) | Linux audio graph, routing policy and Bluetooth connections. | Try a USB headset or a compatible USB headset receiver if simultaneous Bluetooth links break up. |
| OpenSSH, Python, GTK, Tk and Pillow | Authenticated controls and the desktop panels. | Keep control traffic separate from audio if you build another UI. |

These are the components used for this setup. Alternatives are design suggestions. The current launcher expects particular virtual device names in `scripts/EnsureClient.ps1` and `scripts/ReturnBridge.cs`. Update both when changing endpoints and keep the two paths separate.

## Everyday use

Leave Windows apps on **Default**. Playback switches the standard output to CABLE Input. Turning playback off or disconnecting restores the previous output when available. A manual selection takes priority. Communications and microphone defaults stay unchanged. A temporary verification failure can mute the stream while keeping the cable selected so audio does not leak to speakers. If controls remain offline, choose a local output manually.

Open Audio Hub on both desktops. Either panel can start or stop the connection while the Windows panel is running. The panels share the Linux routing state. No login task is required.

| Control | What happens |
| --- | --- |
| Connection | Requests the guarded Ubuntu receiver and the Windows audio process. Keep the Windows panel open. ON requires the peer handshake, LAN packet activity and a fresh Windows return report. |
| Playback | Links the headset and permits Windows audio. OFF unlinks it and replaces the outgoing PCM with silence after synchronization. The connection stays open. |
| Microphone | One click shares the headset mic with the displayed destination. The optional Mac route needs a separate virtual input. After a successful start, the mic resumes on a verified reconnect with the same headset. Turn it off, change headset or change Listen on to cancel. Click Saved while disconnected to cancel. |
| Headset | Choose a detected headset on either desktop. Auto prefers the Linux default when eligible. |
| Close window | Windows hides the panel in the system tray. Click its icon to reopen or right-click and choose **Exit** to disconnect and quit. Linux and macOS minimize the window. Closing releases the mic opened here and keeps playback running. |
| Disconnect and exit | Stops the shared audio session and exits that panel after shutdown checks. The other panel stays available. |

**Wait for OFF before playing private content.** The controls poll periodically. SYNCING means the sender has yet to confirm the playback change. CHECKING or LINKED means the path is unverified. Disconnect for a full stop. A good packet count alone cannot guarantee intelligible speech.

## Build your own

Start with Ubuntu and one Windows machine on the same LAN. Get the Linux headset working on its own first. Install the two desktop components from the same revision. Keep both local settings files out of Git.

### Requirements

- A trusted direct IPv4 LAN, preferably Ethernet. Reserve stable addresses for the host and each authorized Windows interface. SSH carries commands and counters. JackTrip carries **unencrypted UDP audio** on port 4464. Keep it off public networks and never forward that port from the internet.
- Linux desktop with a user systemd session, GTK 3, Python 3.10+, Pillow 9.1+ (python3-pil), PyGObject, PipeWire with JACK and PulseAudio compatibility, WirePlumber, JackTrip, OpenSSH server, Bash, util-linux, iproute2, nftables, iptables and sudo. The guard targets an nftables and iptables configuration like the one used by the example. Review compatibility before installation.
- Windows with Python 3.10+ including Tk, Pillow 9.1+ (`python -m pip install Pillow`), Windows PowerShell 5.1, OpenSSH client, JackTrip with RtAudio support and a trusted .NET Framework compatible single-assembly NAudio DLL. The scripts compile the bridge locally. Verify compatibility using the self-test below.
- Two independent virtual cables with the endpoint names shown above. The example uses VB-CABLE and Virtual Audio Cable Lite. Use official packages under their own license terms. No drivers, binaries or third-party licenses are bundled.
- Both ends use 48 kHz, stereo PCM16 and 256 frames per packet. Ubuntu sends two packet copies for recovery. Check that the network carries these larger datagrams. The return bridge expects this specific JackTrip packet layout.

### 1. Set up Ubuntu

1. Place the project at `~/audio-hub`. Run the desktop panel as the logged-in user. Copy `setup/linux.example.json` to `scripts/local.json` and edit the copy.
2. Run `pw-link -i`, `pw-link -o` and `pactl list short sinks`. Set `bt` to the exact Bluetooth sink name without its port suffix. Set `usb` to a unique USB sink prefix. Leave an unused example placeholder intact. The example expects stereo playback ports FL and FR and a matching mono capture port. Set `swb` only for a headset that exposes the expected LC3-SWB hands-free profile. Map each Windows IPv4 address to its network label in `peers`.
3. Review `setup/audiohub-guard`. An administrator must install a separate root-owned copy at `/usr/local/sbin/audiohub-guard`, mode 0755, and edit its fixed IFACE, SERVER and PEERS constants. PEERS is a Python tuple of permitted Windows addresses. Keep the trailing comma for one address. Leave the repository template blank. The helper validates direct routes and temporarily changes the host firewall for the receiver port.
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

### 2. Set up Windows

1. Install the prerequisites and configure both cables for stereo at 48 kHz. Choose your usual local speakers or headphones as the default output before connecting. Apps pinned to a specific endpoint ignore changes to the system default. Disable device monitoring on the return cable. Keep the local ports 4466 and 4467 free.
2. Configure a key-based SSH alias for the Linux desktop account. Verify the host fingerprint independently before trusting it. Confirm `ssh -o BatchMode=yes hub-host true` works with your alias.
3. Copy `setup/windows.example.json` to `scripts/local.json`. Set the alias, Linux project path relative to the user home, Ubuntu IPv4 and exact trusted executable and DLL paths. Use `Get-NetIPAddress -AddressFamily IPv4` to map local IPv4 addresses to numeric interface indexes in `sources`. The app checks the selected direct route before starting. It never rewrites routes or VPN settings.
4. Test the bridge and open **Audio Hub.cmd**. Keep the project in a private directory writable only by trusted users.

```powershell
powershell.exe -NoProfile -File .\scripts\ReturnBridge.ps1 -CheckOnly
```

### 3. Check both directions

Both panels discover connected Ubuntu stereo outputs identified as headphones or headsets. Auto prefers the Ubuntu default when eligible. Changing the selection turns off microphone sharing and leaves it off. A matching mono capture port is required for microphone return. Keep the configured device names for optimized call mode.

1. Open both panels. Select **Auto** or the desired headset, then turn on **Connection**. Wait for **Connected** and check **Details** on both computers.
2. With the mic off, play quiet Windows audio. Toggle playback from Ubuntu and then from Windows. Confirm that the sound follows both panels.
3. Stop playback and select **Line 1** as a Windows app’s input. Turn on the microphone and check the app’s input meter. Switch the mic off again. Avoid enabling Windows device monitoring.

### 4. Add a Mac (optional)

Follow the [Mac guide](NATIVE.md). Keep the Ubuntu and Windows panels running for the primary headset session. The Mac can control this session without a virtual audio driver. Receiving mic audio inside Mac apps requires a dedicated virtual input.

## Android and iPad

### Android at home

Use the phone’s Bluetooth settings. This path is independent of the Windows app. There is no Audio Hub mobile app or mobile toggle in this release.

1. Connect the headset to Ubuntu and select it for output and input in Ubuntu Sound settings. For a first call test, prefer a supported USB headset receiver.
2. Open Ubuntu Bluetooth settings, then pair the phone with the Ubuntu computer. Confirm the pairing code on both devices.
3. On Android, open the paired computer’s settings under **Connected devices**. Enable **Media audio** if offered. Play something quietly and check that the phone stream reaches the headset through Linux. For calls, enable **Phone audio** if available and choose the computer as the call’s Bluetooth device. Names and options vary. See [Android Bluetooth help](https://support.google.com/android/answer/9769184?hl=en).
4. With Windows mic sharing off, make a short test call with a consenting person. Confirm that both people can hear each other and check mute separately. Ubuntu needs the appropriate Bluetooth roles and audio routing. Use `pw-link -l` to inspect the links before adding any manually.

**What worked here.** Android audio appeared in PipeWire. A two-way call worked with the phone connected to Ubuntu over Bluetooth and the headset using its USB receiver. Using Bluetooth for both links caused call audio failures in the same setup. Reconnect and mute behavior still need testing. The desktop microphone switch controls desktop mic sharing only. Use the phone’s own mute control for phone calls.

### iPad

An iPad is a possible additional media source. If Ubuntu advertises a compatible Bluetooth audio receiver, try pairing it from [Settings → Bluetooth on iPad](https://support.apple.com/en-gb/guide/ipad/ipad997da4cf/ipados). Check for an incoming stream on Ubuntu. A physical line input with a compatible audio adapter is another experiment. iPad audio, calls and controls are untested.

## Roadmap

**Listen away from home.** A future Android listener could receive a mix from Ubuntu over mobile data or another Wi-Fi network. The headset would then connect directly to the phone. The idea is live listening without storing a recording.

- Start with a listen-only stream. Let the owner choose which home apps are shared and stop the session from either end.
- Require explicit device authorization, encrypted transport, revocation and an obvious streaming indicator. Leave microphones out of the mix by default.
- Test mobile bandwidth changes, delay, Bluetooth handover, battery use and automatic recovery after the phone changes networks.

This is a proposal. Today’s client checks for a direct LAN route. Do not expose the current JackTrip port to the internet.

Further work includes iPad playback and testing the Mac panel on physical hardware. See the [translation prompt](TRANSLATION-PROMPT.md) to help with documentation.

## Troubleshooting and removal

- Windows automatic switching uses the undocumented IPolicyConfig interface. If switching fails, select your output manually. If the panel crashes while the cable is selected, reopen it to recover the saved output. Keep the local output-restore.json file private.

- Waiting for Windows means Ubuntu is ready for the Windows connection. Check the Windows panel, configured SSH alias, audio endpoints and direct LAN route. An unrelated JackTrip process blocks startup.
- Check `systemctl --user status audiohub-lan.service` and `journalctl --user -u audiohub-lan.service` for receiver errors. The service runs the guard and one receiver. The Windows panel manages one JackTrip process and one PowerShell bridge. The mic can also hold a temporary call-mode stream and two PipeWire links.
- Missing and recovered counters refer to the return path. Empty observations count queue reads at packet arrival, not audible dropout measurements. Trims limit excess queued delay. Keep the microphone off for high-quality Bluetooth playback.
- If a window crashes, reopen it to recover the session. If SSH fails, use the Linux panel to disconnect. For manual shutdown run `systemctl --user stop audiohub-lan.service`. Check for a retained guard after an abnormal exit. Only close it after the receiver stops.
- To uninstall, disconnect, exit both panels, remove the user unit and reload the user manager. Have the administrator remove the helper permission and installed helper after confirming firewall cleanup. Remove the project folders when no longer needed.

## Developing the controls

The desktop launchers use native GTK and Tk widgets. `scripts/presentation.py` defines the rows, icons, status labels, microphone status and shutdown flow. `scripts/hub_ui.py` manages the control channel. The UI tests use synthetic states and never connect to audio devices.

```sh
python tests/test_presentation.py
python tests/preview.py preview.png
```

On Linux use `python3` and a graphical session or `xvfb-run`. The Windows preview helper needs a Pillow version that supports capturing an individual window. The desktop panel itself does not capture windows.
