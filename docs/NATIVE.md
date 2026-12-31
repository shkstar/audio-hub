# Native Audio Hub preview

The two desktop panels use their original Windows Tk and Ubuntu GTK widgets. Hub selection, playback and sharing are independent. The preview has its own session. The original panel still handles everyday playback and mic return.

## Start

- Put the matching versions of `studio.py`, `hub_audio.py`, `hub_room.py`, `presentation.py`, `hub_ui.py` and `receiver-panel.py` in the Ubuntu project's `native/` folder. Run `python3 native/studio.py` there as the desktop user. The existing GTK and Pillow dependencies are required.
- Open **Audio Hub Preview.cmd** on Windows. The app uses the existing local SSH alias and project path. It requires the same NAudio installation as the Windows bridge. A verified SSH login is required. No invitation links, new network ports, background service or changes to the default audio device.
- Both windows should list both computers. Windows retries while Connection is requested. Turning Connection off cancels the retry. Only one window per platform is supported.

## Try a route

1. Switch **Mix here** on at either desktop. The selected computer combines the sources. Ubuntu still owns the room, so keep its preview open.
2. On the listening desktop, choose a local **Output** and switch **Listen here** on. No device is selected automatically. Start with low headphone volume.
3. On the source desktop choose **Test tone** and switch **Share audio** on. The generated signal lasts three seconds. No microphone is opened. Do not select real sources during a private call.
4. To move either role, turn its switch on at the destination. The room stops source sharing on handover. Review the new route before sharing again.
5. The window close button minimizes and releases local sharing. **Disconnect and exit** closes this preview. Closing the Ubuntu room ends the preview session for everyone.

Windows can share the stereo 48 kHz virtual playback cable after the existing client releases it. The preview refuses to use it while JackTrip is running. It never switches system defaults. Ubuntu offers individual playback streams reported by PulseAudio compatibility services. Some PipeWire versions may not support per-stream monitoring. Keep private audio paused until isolation has been verified. Linux playback is not automatically muted at the source. Never feed an output back into its own input.

## Design and test limits

The Ubuntu window owns a user-only Unix socket. SSH connects the Windows process to the socket over standard input/output. Devices sharing that Linux account are trusted. A route revision invalidates stale audio and the room assigns each stream a sender. A bounded queue contains 20 ms blocks of 48 kHz stereo PCM16. Timing varies on SSH, especially through a VPN. The Details counters measure blocks, not physical sound. Keep the existing desktop panels for low-latency use.

Run the original desktop unit tests before changing the shared adapters. `tests/test_studio.py` uses a separate socket and three synthetic peers. On Windows the remote test scripts must also be copied into the Ubuntu native folder. `tests/test_pair.py` runs from Windows and verifies synthetic samples in both directions. These tests never open an audio endpoint. `tests/preview_studio.py` renders only made-up device names.

Still needed before replacing the original app: a tested low-jitter media path, physical endpoint and unplug tests, independent room migration, private mic routing, and a native macOS adapter. No mobile app is included.
