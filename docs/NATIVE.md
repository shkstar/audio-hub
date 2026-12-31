# Add a Mac or mix audio from more devices

[Overview](../README.md) · [Set up Windows and Ubuntu](SETUP.md) · [Troubleshooting](FIRST-RUN.md)

Use **Listen on** for ordinary playback. Choose Ubuntu to hear Windows apps through the headset paired with Ubuntu. Choose Windows to send a selected Ubuntu app to a Windows output. In that direction, choose the output and enable playback on Windows first, then enable playback on Ubuntu. Choose the Ubuntu app under **Advanced** if several are playing.

## Connect a Mac

The Mac panel controls the same Windows and Ubuntu session. **Connection** still requires those two computers. On the Mac, the reverse playback route shows **Remote** because source and output selection happen on the other desktops. You can listen to a separate room mix on the Mac under **Advanced**.

1. Check out the same revision on all three desktops. Finish [the base setup](SETUP.md#build-your-own). Keep the Windows and Ubuntu panels open.
2. On the Mac, use Python 3.10+ with Tk, Pillow 9.1+ and OpenSSH. Check Tk with `python3 -m tkinter`. No audio driver is needed for remote controls.
3. Set up a key-based SSH alias for the Ubuntu desktop account. Verify its host key independently and test `ssh -o BatchMode=yes -o StrictHostKeyChecking=yes hub-host true` using your own alias.
4. Copy [mac.example.json](../setup/mac.example.json) to `scripts/native.json` on the Mac. Replace `ssh` with that alias and `remote` with the project folder relative to the Ubuntu user's home. Keep the first peer pointed at Ubuntu. Never put passwords or keys in this file.
5. From the project directory run `sh "Audio Hub Mac.command"`. Check the status, headset and microphone direction before sharing.

### Receive the headset mic in a Mac app

**Experimental.** The controls, route checks and sample handling have simulated tests. Core Audio, Bluetooth call mode and end-to-end voice quality still need testing on a physical Mac.

- **Send to Windows** is the default. One click on **Microphone** shares the Ubuntu headset mic with Windows. Choose **Line 1** in the Windows app.
- **Send to this Mac** requires [sounddevice](https://python-sounddevice.readthedocs.io/) in the same Python environment and a dedicated [BlackHole 16ch](https://github.com/ExistentialAudio/BlackHole) device. Ubuntu needs `pw-record` and `setpriv`. Install these separately when you need this route.
- Leave the normal Mac output on speakers or headphones. Reserve BlackHole 16ch exclusively for this return. Never use it for monitoring, an aggregate output or room sharing. The optional BlackHole 2ch room source is separate.
- Turn the mic off or cancel **Saved**. On the Mac choose **Advanced → Send mic to → This Mac**, go back and check **Ubuntu → Mac**. Select **BlackHole 16ch** in the receiving app and click **Microphone** on the Mac. The first two channels carry identical mono audio. Grant the receiving app only the system permissions it needs.
- The Mac requests the selected headset over a dedicated SSH stream. All panels can stop it. A successful start saves the route for the next verified connection with that headset and Mac. Keep the Mac panel running. Turn the mic off, cancel **Saved**, or change the headset or playback destination to cancel automatic sharing. Select **Windows 11** on the Mac to go back to the default direction.
- If the required virtual device is missing, ambiguous or the default output, the Mac refuses the route. An active indicator confirms a shared stream. Check the receiving app's input meter and audio separately.

## Mix audio in Advanced

1. Set **Listen on** to Ubuntu. Open **Advanced** on the computers taking part. A Mac with the SSH configuration above joins through Ubuntu.
2. **Mix here** selects the desktop that combines the sources. Choose a **Local output** on the listening desktop, then turn on **Listen here**. Start at low volume.
3. Choose **Audio source → Test tone** on another desktop and turn on **Send to room**. The three-second sample checks playback without opening a microphone. The room has its own audio path and does not change primary microphone sharing.
4. Select a real source only after checking the route. Moving the mix or listener stops room sharing. Do not feed an output back into its input.

| Desktop | Room audio |
| --- | --- |
| Ubuntu | Select an app reported by the PulseAudio compatibility layer. Support varies. Local playback can continue. |
| Windows | The stereo playback cable must be free. Room capture refuses it while JackTrip is running. |
| Mac | Local playback requires sounddevice. Sharing system audio requires an explicitly routed BlackHole 2ch device. |

The room uses private sockets and SSH with 20 ms blocks of 48 kHz stereo PCM16. Each desktop type has one room identity. Timing can vary over SSH. Packet counters cannot measure what a listener heard.

## Close or disconnect

Windows hides the panel in the notification area. Click its icon to reopen or right-click and choose **Exit**. The other desktops minimize. Closing the window releases a mic opened there and leaves playback running. **Disconnect and exit** stops the shared session and quits the local panel. Turn the mic off first if you want to forget the saved route.

## Tests

Run `python tests/test_mac_return.py` for simulated Mac controls and virtual endpoints. On Ubuntu run `python3 tests/test_sync.py` for shared microphone state. `tests/test_studio.py` exercises three synthetic peers. On a configured Windows and Ubuntu pair, run `python tests/test_pair.py` and repeat with `--reverse` to check in-memory samples in both directions. These tests use no live microphone.
