# Native Audio Hub preview

The two desktop panels use their original Windows Tk and Ubuntu GTK widgets. Hub selection, playback and sharing are independent. The preview has its own session. The original panel still handles everyday playback and mic return.

## Start the desktop app

- Windows and Ubuntu have **Open Hub** in the original panel. The separate launchers are **Audio Hub Preview.cmd** on Windows and `python3 native/studio.py` on Ubuntu. The preview does not take over the installed mic or change audio defaults.
- On Ubuntu keep the matching `studio.py`, `hub_audio.py`, `hub_room.py`, `presentation.py`, `hub_ui.py` and `receiver-panel.py` under `native/` in the project folder. Use the existing GTK and Pillow dependencies.
- On macOS open **Audio Hub Mac.command** from the extracted folder or run `python3 scripts/studio.py`. The app uses Python 3.11+, Tk and Pillow. The optional sounddevice package with PortAudio provides Core Audio playback. For sharing app audio the only accepted capture endpoint is BlackHole 2ch at 48 kHz. Route the source application to that device manually. No driver is required for the room controls, synthetic source or mixer. No Mac hardware has been tested.

## Connection settings

Set **Room role** to Server on exactly one desktop and Client on the others. The role is remembered locally. Stop sharing and turn off Listen here before changing the room role. Reassigning the room starts a fresh session. Only the server must stay open. It does not have to mix or play audio.

The SSH direction stays independent of these roles. Windows reuses its existing verified alias and remote folder. Linux can either host a room or wait for an invitation as a client. To reverse the default setup, select Client on Linux and Server on Windows. The Windows host initiates SSH to the Linux client. No SSH service on Windows is needed.

For a new desktop, place a private `native.json` beside `studio.py` only on the computer that initiates SSH. For example, a Mac joining or hosting through an existing trusted Ubuntu alias can use

```json
{"peers":[{"ssh":"hub-host","remote":"Documents/Audio Hub","code":"native"}]}
```

Set remote to the project path under the SSH account's home directory. Use code "scripts" if the remote helper is under scripts, as in the Mac package. Use only one SSH initiator per pair. A server contacts each configured peer, a client contacts the first. Without a configured peer, Linux and Mac accept the SSH helper over a private Unix socket. For a Windows-hosted three-computer setup configure both Unix peers on Windows and leave both clients passive. Windows needs outbound SSH. Each desktop type has one room identity. Never include a password or key in the file.

## Try a route

1. Switch **Mix here** on at either desktop. The selected computer combines the sources. Keep the chosen server open.
2. On the listening desktop, choose a local **Output** and switch **Listen here** on. No device is selected automatically. Start with low headphone volume.
3. On the source desktop choose **Test tone** and switch **Share audio** on. The generated signal lasts three seconds. No microphone is opened. Do not select real sources during a private call.
4. To move either role, turn its switch on at the destination. The room stops source sharing on handover. Review the new route before sharing again.
5. The window close button minimizes and releases local sharing. **Disconnect and exit** closes this preview. Closing the server ends the preview session for everyone.

Windows can share the stereo 48 kHz virtual playback cable after the existing client releases it. The preview refuses to use it while JackTrip is running. It never switches system defaults. Ubuntu offers individual playback streams reported by PulseAudio compatibility services. Some PipeWire versions may not support per-stream monitoring. Keep private audio paused until isolation has been verified. Linux playback is not automatically muted at the source. Never feed an output back into its own input.

## Design and test limits

The server owns the room in memory. An authenticated SSH helper connects to a private socket on Linux or macOS. Devices sharing that Linux account are trusted. A route revision invalidates stale audio and the room assigns each stream a sender. A bounded queue contains 20 ms blocks of 48 kHz stereo PCM16. Timing varies on SSH, especially through a VPN. The Details counters measure blocks, not physical sound. Keep the existing desktop panels for low-latency use.

Run the original desktop unit tests before changing the shared adapters. `tests/test_studio.py` uses a separate socket and three synthetic peers. On Windows the remote test scripts must also be copied into the Ubuntu native folder. `tests/test_pair.py` runs from Windows and verifies synthetic samples in both directions. Use `--reverse` for the Windows server test. These tests never open an audio endpoint. `tests/preview_studio.py` renders only made-up device names.

Still needed before replacing the original app: a tested low-jitter media path, physical endpoint and unplug tests, independent room migration, private mic routing, and physical macOS validation. No mobile app is included.
