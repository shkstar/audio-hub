<h1 align="center">Audio Hub</h1>
<p align="center"><strong>One headset. Three desktops.</strong></p>

[English](README.md) · [Français](README.fr.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-Hant.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [Türkçe](README.tr.md) · [Español](README.es.md)

Leave your headset paired with Ubuntu. Hear Windows apps alongside Linux audio and send the headset mic to Windows or a configured Mac. I built Audio Hub to stop switching Bluetooth devices every time I changed computers.

**[Setup guide](docs/SETUP.md)** · [First run & troubleshooting](docs/FIRST-RUN.md) · [Mac & advanced audio](docs/NATIVE.md)

| Ubuntu | Windows |
| :---: | :---: |
| <picture><source media="(prefers-color-scheme: dark)" srcset="docs/linux-dark.png"><img src="docs/linux.png" width="370" alt="Ubuntu · Audio Hub"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/windows-dark.png"><img src="docs/windows.png" width="370" alt="Windows · Audio Hub"></picture> |

<sub>Screenshots use simulated devices. The panels follow your system theme.</sub>

## One headset for calls, dictation and reading aloud

- **Join a Windows call.** Leave the headset connected to Ubuntu. Set **Listen on** to **Ubuntu**, turn on **Playback** and choose **Line 1** as the meeting app’s microphone. Check **Ubuntu → Windows 11** before turning on **Microphone**. You can hear and speak through the same headset.

- **Dictate a reply (speech to text).** Choose the headset mic directly on Ubuntu, **Line 1** on Windows or **BlackHole 16ch** on a [configured Mac](docs/NATIVE.md) (experimental). Start dictation in your app. Audio Hub shares the mic with one remote desktop at a time.

- **Listen to a document (text to speech).** Use your app’s **Read aloud** feature. Hear Ubuntu and Windows through the same headphones. For Mac audio, use **BlackHole 2ch** and **Advanced → Send to room**, then **Listen here** on Ubuntu. Leave the mic off.

## Choose where you listen

- **[Ubuntu](docs/SETUP.md#1-set-up-ubuntu)** · Pair the headset here and mix local sound with Windows playback.
- **[Windows](docs/SETUP.md#2-set-up-windows)** · Send desktop sound or receive the headset mic in an app via **Line 1**.
- **[macOS](docs/NATIVE.md)** · Control the paired desktops. Optional mic input uses **BlackHole 16ch**. Hardware testing is pending.

Start with Ubuntu and Windows on a trusted LAN. After setup, open both panels, turn on **Connection** and wait for **Connected**. Pick a **Headset**, choose **Listen on** and turn on **Playback**.

> [!IMPORTANT]
> One click on **Microphone** shares immediately with the destination shown. A successful start saves the route for the next verified reconnect. Turn it off or click **Saved** to cancel. Switching headsets or playback destinations clears the saved route.

**[More devices](docs/SETUP.md#android-and-ipad)** · Android can feed audio into Ubuntu over Bluetooth. iPad support and listening away from home are experiments. There is no mobile app yet.

> [!WARNING]
> JackTrip audio travels over unencrypted UDP. Keep it on a trusted LAN and never forward the audio port. Controls use SSH. Keep settings, keys and logs private.

## Feedback and sharing

Suggestions and fixes are welcome. This project is source-available. You can use, adapt and share the code free of charge. If you distribute it or offer it as a service, publish the corresponding source under the same terms. Paid offerings are prohibited.

[Audio Hub Free Sharing License 1.0](LICENSE)

---

[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
