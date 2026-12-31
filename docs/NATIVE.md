# Native Audio Hub preview

The native Windows and Ubuntu panels combine the established headset controls and optional multi-device mixing.

## Start the desktop app

- Start **Audio Hub.cmd** on Windows and `python3 scripts/receiver-panel.py` on Ubuntu. The previous Preview launchers are compatibility shortcuts.
- Keep the matching Python modules under scripts on both computers. The existing SSH alias uses a copy of hub_room.py under native on Ubuntu. Use the existing GTK and Pillow dependencies.
- On macOS open **Audio Hub Mac.command** from the extracted folder or run `python3 scripts/studio.py`. The app uses Python 3.11+, Tk and Pillow. The optional sounddevice package with PortAudio provides Core Audio playback. For sharing app audio the only accepted capture endpoint is BlackHole 2ch at 48 kHz. Route the source application to that device manually. No driver is required for the room controls, synthetic source or mixer. No Mac hardware has been tested.

## Everyday controls

Windows and Ubuntu share one window per computer. Both launchers open it. **Connection** controls the desktop link. **Playback** sends Windows audio to the Ubuntu headset in the default configuration. **Microphone** sends the Ubuntu headset mic to Windows Line 1 independently of playback. Select Line 1 in the receiving Windows application. Never choose CABLE Output for a voice call.

Both desktop panels start mic sharing with one click. After the first successful start, Ubuntu stores a local route identifier. A fresh verified connection with the same headset can restart the mic, even after an unexpected disconnect. Closing to the tray releases a mic opened here for this session only. Switch Microphone off before disconnecting to prevent automatic return, or click Saved while disconnected. Changing headset or listening destination clears the preference. A muted or missing mic is never force-enabled.

**Listen on** selects the playback destination on both desktops. Choose Ubuntu for a headset attached to Ubuntu or Windows for a device attached to Windows. The app assigns the connection and mixing roles. Changing the destination stops playback sharing and the mic. With Windows selected, choose a local Windows output and turn Playback on to arm it. On Ubuntu start the application and press Playback to send the displayed app. Use Advanced to select among multiple applications. Physical reverse playback is experimental. The existing JackTrip link remains available for microphone return and control still uses the Ubuntu account.

## Advanced multi-device controls

Open **Advanced** on both desktops to use a separate mix. **Listen here** moves only that mix. **Audio source** chooses an application or a short diagnostic tone. **Send to room** sends that source, never the microphone. The normal Windows playback route is independent. The Mac app currently uses the multi-device controls only.

The SSH direction stays independent of these roles. Windows reuses its existing verified alias and remote folder. Linux can either host a room or wait for an invitation as a client. To reverse the default setup, select Windows under **Listen on** from either desktop. The Windows host initiates SSH to the Linux client. No SSH service on Windows is needed.

For a new desktop, place a private `native.json` beside `studio.py` only on the computer that initiates SSH. For example, a Mac joining or hosting through an existing trusted Ubuntu alias can use

```json
{"peers":[{"ssh":"hub-host","remote":"Documents/Audio Hub","code":"native"}]}
```

Set remote to the project path under the SSH account's home directory. Use code "scripts" if the remote helper is under scripts, as in the Mac package. Use only one SSH initiator per pair. A server contacts each configured peer, a client contacts the first. Without a configured peer, Linux and Mac accept the SSH helper over a private Unix socket. For a Windows-hosted three-computer setup configure both Unix peers on Windows and leave both clients passive. Windows needs outbound SSH. Each desktop type has one room identity. Never include a password or key in the file.

## Try a route

1. Switch **Mix here** on at either desktop. The selected computer combines the sources. Keep the chosen server open.
2. On the listening desktop, choose a local **Output** and switch **Listen here** on. No device is selected automatically. Start with low headphone volume.
3. On the source desktop choose **Test tone** and switch **Send to room** on. The generated signal lasts three seconds. No microphone is opened. Do not select real sources during a private call.
4. To move either role, turn its switch on at the destination. The room stops source sharing on handover. Review the new route before sharing again.
5. On Windows, closing hides the window in the system tray and releases the mic opened here. Normal headset playback continues. Click the icon or reopen the launcher to restore the window. Right-click the tray icon and choose **Exit** to disconnect and quit. Other desktops minimize on close. **Disconnect and exit** disconnects desktop audio and closes the local app. Closing the server ends the preview session for everyone.

Windows can share the stereo 48 kHz virtual playback cable after the existing client releases it. The preview refuses to use it while JackTrip is running. It never switches system defaults. Ubuntu offers individual playback streams reported by PulseAudio compatibility services. Some PipeWire versions may not support per-stream monitoring. Keep private audio paused until isolation has been verified. Linux playback is not automatically muted at the source. Never feed an output back into its own input.

## Design and test limits

The server owns the room in memory. An authenticated SSH helper connects to a private socket on Linux or macOS. Devices sharing that Linux account are trusted. A route revision invalidates stale audio and the room assigns each stream a sender. A bounded queue contains 20 ms blocks of 48 kHz stereo PCM16. Timing varies on SSH, especially through a VPN. The Details counters measure blocks, not physical sound. Keep the existing desktop panels for low-latency use.

Run the original desktop unit tests before changing the shared adapters. `tests/test_studio.py` uses a separate socket and three synthetic peers. On Windows the remote test scripts must also be copied into the Ubuntu native folder. `tests/test_pair.py` runs from Windows and verifies synthetic samples in both directions. Use `--reverse` for the Windows server test. These tests never open an audio endpoint. `tests/preview_studio.py` renders only made-up device names.

Still needed before replacing the original app: a tested low-jitter media path, physical endpoint and unplug tests, independent room migration, private mic routing, and physical macOS validation. No mobile app is included.
