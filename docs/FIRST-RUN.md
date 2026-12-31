# Audio Hub first run and recovery

Earlier builds could show a connection while playback was silent, or briefly return sound to local speakers. If you tried one, check that both desktops use the same revision before tuning anything. Back up your private settings locally. Keep both panels open and pause private audio during setup.

## Test one direction at a time

1. **Start on Linux.** Verify quiet local playback in the headset. With the mic off, select the headset explicitly in Audio Hub. Auto follows the eligible Linux default, which may change when another device connects.
2. **Connect from either panel.** Wait for both to show Connected. Open Details. Check that the network path and output match what you intended. SSH controls the panels. The audio has a separate UDP path.
3. **Test Windows playback.** Leave the test app on Default. Start a quiet, non-private clip. Playback ON should select CABLE Input. Playback OFF should restore the previous available local output. Pause the clip before switching OFF if speakers would be disruptive.
4. **Test the return only when ready to share.** Choose Line 1 as the receiving app input. One click on any panel starts sharing with the displayed destination. For a Mac destination, use BlackHole 16ch in the Mac app. A successful start saves the route for a verified reconnect. Turn Microphone off or cancel Saved to forget it. Check the app meter, then switch the mic OFF. Switching headsets also stops sharing. An active meter alone cannot prove speech is clear.

## Find the first failing step

| Symptom | Check first |
| --- | --- |
| Waiting even though SSH works | Check that one client and one receiver are running. Compare the selected source address with the receiver allowlist for the configured UDP port. Ethernet and Wi-Fi can use different addresses. Keep VPNs and firewall protections enabled. |
| CHECKING, LINKED or SYNCING persists | Compare both panels and the freshness of the Windows return report. Avoid starting another client. Reopen a crashed panel before changing routes. |
| Connected but silent, or sound on speakers | Check the app output override, Windows default, cable assignment and both Linux playback links. A manual Windows output change takes priority. If the panel crashed, reopen it to recover the saved output. |
| Headset absent or mic unavailable | Connect it to Linux first. Check the active port and stereo playback ports. The return needs a matching mono capture port. Do not substitute the laptop mic. |
| Desktop sound in a call, echo or feedback | Switch mic OFF. Check that the app reads Line 1, never CABLE Output. Keep monitoring disabled and use independent cables for the two directions. |
| Playback stops only while the headset mic is shared | Check the selected headset, call volume and playback links. If call mode works on its own but a direct mic link silences playback, see [separate the Bluetooth mic path](#separate-the-bluetooth-mic-path). |
| Brief interruptions with the mic off | If the headset is connected to two devices, temporarily disconnect the second device without unpairing it. Compare playback and the connection counters before adjusting buffers. |
| Muffled only with mic ON | Compare playback with mic OFF. Bluetooth call mode can reduce playback quality. Check the active profile before changing network buffers. |
| Crackles, gaps or growing delay | Note the time and compare counter changes over the same short interval. Check playback underruns and overflows separately from return packet loss and trims. Zero missing packets can coexist with late arrivals or local audio stalls. Compare Linux local playback. Change one variable at a time and undo changes that do not help. |

### Separate the Bluetooth mic path

This optional setting applies to the Ubuntu headset mic sent to Windows. It requires `pw-record` and `pw-play`. Use it only for affected Bluetooth headsets. Turn off the mic and disconnect before editing the private Ubuntu `scripts/local.json`. Set `isolated_mics` to a JSON list containing the affected sink name from `pactl list short sinks`. Keep that identifier out of Git. Reopen the panels on all connected desktops so their control processes read the change.

The two helpers pass mono audio through an in-memory pipe. Only the selected headset is used as input. The output connects to the two JackTrip send ports and has no default speaker target. Verify playback and the **Line 1 recording input** meter together. Turn off the mic after testing. Call mode can still reduce quality until Bluetooth returns to stereo. To undo, set `isolated_mics` to `[]` and reopen the panels.

For local inspection on Linux use `pactl list short sinks`, `pw-link -l` and `systemctl --user status audiohub-lan.service`. On Windows use the Sound mixer and `Find-NetRoute -RemoteIPAddress <receiver-address>` with your own receiver address. Keep raw output private.

## Copy this into a local coding agent

```text
Read the Audio Hub README and docs/FIRST-RUN.md. My symptom is [describe it].
Start read-only. Check both versions, panel states, selected output, audio
endpoints, active links, client count, route and allowed source. Separate
control, playback and mic return. Compare counter deltas around the fault.
Preserve working audio and VPNs. Never enable the mic, capture audio, upload
logs or change system settings without my approval. Report the first failing
step, evidence and a reversible fix. After approval test one change at a time,
verify both panels agree, and provide rollback steps. Redact personal paths,
addresses, device names, identifiers and secrets from any shared report.
```

For a public issue, share the revision, operating systems, affected direction, steps to reproduce, panel states and counter changes. Omit raw logs, local configuration, audio and identifying screenshots.
