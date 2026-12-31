<h1 align="center">Audio Hub</h1>
<p align="center"><strong>Tek kulaklık, üç bilgisayar.</strong></p>

[English](README.md) · [Français](README.fr.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-Hant.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [Türkçe](README.tr.md) · [Español](README.es.md)

Kulaklık Ubuntu’ya bağlı kalsın. Bluetooth bağlantısını değiştirmeden Windows ve Linux seslerini birlikte dinleyin, mikrofonu Windows’a veya yapılandırılmış bir Mac’e gönderin.

**[Kurulum](docs/SETUP.md)** · [İlk çalıştırma](docs/FIRST-RUN.md) · [Mac ve gelişmiş ses](docs/NATIVE.md)

| Ubuntu | Windows |
| :---: | :---: |
| <picture><source media="(prefers-color-scheme: dark)" srcset="docs/linux-dark.png"><img src="docs/linux.png" width="370" alt="Ubuntu · Audio Hub"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/windows-dark.png"><img src="docs/windows.png" width="370" alt="Windows · Audio Hub"></picture> |

<sub>Ekran görüntülerinde temsili cihazlar kullanılır. Paneller sistem temasını izler.</sub>

## Tek kulaklıkla arama yapın, yazdırın ve metin dinleyin

- **Windows’ta toplantıya katılın.** Kulaklık Ubuntu’ya bağlı kalsın. **Listen on** altında **Ubuntu** seçeneğini belirleyin ve **Playback** düğmesini açın. Toplantı uygulamasında mikrofon olarak **Line 1** seçin. **Ubuntu → Windows 11** yönünü doğrulayıp **Microphone** düğmesini açın.

- **Yanıtınızı sesle yazın (konuşmayı metne dönüştürme).** Ubuntu’da kulaklık mikrofonunu, Windows’ta **Line 1** veya [yapılandırılmış Mac’te](docs/NATIVE.md) **BlackHole 16ch** seçin (deneysel). Uygulamanızda dikteyi başlatın. Mikrofon aynı anda yalnızca bir uzak bilgisayarla paylaşılabilir.

- **Bir belgeyi dinleyin (metni konuşmaya dönüştürme).** Uygulamanızda sesli okumayı başlatın. Ubuntu ve Windows sesini aynı kulaklıkta duyabilirsiniz. Mac’te **BlackHole 2ch** ve **Advanced → Send to room** kullanın, ardından Ubuntu’da **Listen here** seçeneğini açın. Mikrofon kapalı kalabilir.

## Dinleme yerini seçin

- **[Ubuntu](docs/SETUP.md#1-set-up-ubuntu)** · Kulaklığı buraya bağlayın ve yerel sesi Windows sesiyle karıştırın.
- **[Windows](docs/SETUP.md#2-set-up-windows)** · Masaüstü sesini paylaşın veya uygulamada mikrofon olarak **Line 1** seçin.
- **[macOS](docs/NATIVE.md)** · İki bilgisayarı yönetin. **BlackHole 16ch** ile mikrofon girişi henüz gerçek bir Mac’te denenmedi.

Ubuntu ve Windows’u güvenilir bir yerel ağda kurun. İki paneli açın, **Connection** düğmesini açıp **Connected** durumunu bekleyin. **Headset** ve **Listen on** seçimlerini yapıp **Playback** düğmesini açın.

> [!IMPORTANT]
> **Microphone** düğmesine tek tıklamayla ses hemen gösterilen hedefe gider. Başarılı olursa bir sonraki doğrulanmış bağlantıda yeniden başlar. İptal etmek için mikrofonu kapatın veya **Saved** seçeneğine tıklayın. Kulaklık veya oynatma hedefi değişirse tercih silinir.

<details>
<summary>Kurulum · Ubuntu + Windows</summary>

Ubuntu ve aynı LAN üzerindeki bir Windows makinesiyle başlayın. Önce Linux kulaklığının tek başına çalışmasını sağlayın. İki masaüstü bileşenini aynı sürümden kurun. Yerel ayar dosyalarını Git dışında tutun.

### Gereksinimler

- Tercihen Ethernet üzerinden güvenilir, doğrudan IPv4 LAN. Ana bilgisayar ve yetkili istemci arayüzleri için sabit adresler ayırın. SSH komutları ve sayaçları taşır. JackTrip, 4464 portunda **şifrelenmemiş UDP sesi** taşır. Genel ağlardan uzak tutun ve bu portu internetten yönlendirmeyin.
- Linux masaüstünde kullanıcı systemd oturumu, GTK 3, Python 3.10+, Pillow 9.1+ (python3-pil), PyGObject, JACK ve PulseAudio uyumlu PipeWire, WirePlumber, JackTrip, OpenSSH server, Bash, util-linux, iproute2, nftables, iptables ve sudo gerekir. Guard, örnekteki kurulumla uyumlu nftables ve iptables yapılandırmasını hedefler. Kurulumdan önce uyumluluğu inceleyin.
- Windows üzerinde Python 3.10+ ve Tk, Pillow 9.1+ (`python -m pip install Pillow`), Windows PowerShell 5.1, OpenSSH client, RtAudio destekli JackTrip ve .NET Framework uyumlu güvenilir tek derleme NAudio DLL gerekir. Betikler köprüyü yerel olarak derler. Uyumluluğu aşağıdaki self-test ile doğrulayın.
- Yukarıdaki uç nokta adlarına sahip iki bağımsız sanal kablo gerekir. Örnek VB-CABLE ve Virtual Audio Cable Lite kullanır. Resmî paketleri kendi lisans koşullarına göre kullanın. Sürücü, ikili dosya veya üçüncü taraf lisansları dahil değildir.
- Her iki uçta da 48 kHz, stereo PCM16 ve paket başına 256 frame kullanılır. Linux sunucusu kurtarma için iki paket kopyası gönderir. Ağın bu büyük datagramları taşıdığını doğrulayın. Return bridge belirli JackTrip paket düzenini bekler.

### 1. Ubuntu

1. Projeyi `~/audio-hub` konumuna yerleştirin. Masaüstü panelini oturum açmış kullanıcı olarak çalıştırın. `setup/linux.example.json` dosyasını `scripts/local.json` olarak kopyalayın ve kopyayı düzenleyin.
2. `pw-link -i`, `pw-link -o` ve `pactl list short sinks` komutlarını çalıştırın. `bt` değerini port son eki olmayan tam Bluetooth sink adına ayarlayın. `usb` değerini benzersiz bir USB sink ön ekine ayarlayın. Kullanılmayan örnek yer tutucuyu bırakın. Örnek FL ve FR stereo playback portları ile karşılık gelen mono capture portunu bekler. `swb`, yalnızca kulaklığın beklenen LC3-SWB hands-free profile sunması durumunda ayarlayın. `peers` içinde her istemci IPv4 adresini ağ etiketiyle eşleştirin.
3. `setup/audiohub-guard` dosyasını inceleyin. Bir yönetici ayrı, root sahipliğini taşıyan bir kopyayı 0755 moduyla `/usr/local/sbin/audiohub-guard` konumuna kurmalı ve sabit IFACE, SERVER ile PEERS sabitlerini düzenlemelidir. PEERS, izin verilen istemci adreslerinden oluşan bir Python tuple’ıdır. Tek adres için sondaki virgülü bırakın. Depo şablonu boş bırakılmalıdır. Yardımcı doğrudan rotaları doğrular ve alıcı portu için ana bilgisayar güvenlik duvarını geçici olarak değiştirir.
4. Yönetici `visudo` kullanarak yalnızca aşağıdaki üç komutu yetkilendirebilir; USER yerine masaüstü hesabını yazın. Yardımcıyı ve üst dizinlerini kullanıcının yazamasına karşı koruyun. Checkout veya genel amaçlı kabuk için sudo vermeyin.

```text
USER ALL=(root) NOPASSWD: /usr/local/sbin/audiohub-guard open, /usr/local/sbin/audiohub-guard status, /usr/local/sbin/audiohub-guard close
```

5. İsteğe bağlı user unit’i kurun ve paneli başlatın. Unit oturum açıldığında devre dışı kalır. Proje taşınırsa ExecStart ve Windows remote folder’ı birlikte ayarlayın.

```sh
cd ~/audio-hub
mkdir -p ~/.config/systemd/user
install -m 0644 setup/audiohub-lan.service ~/.config/systemd/user/
systemctl --user daemon-reload
python3 tests/test_sync.py
python3 scripts/receiver-panel.py
```

### 2. Windows

1. Gereksinimleri kurun ve iki kabloyu 48 kHz stereo olarak yapılandırın. İstenen Windows uygulamalarını **CABLE Input** çıkışına yönlendirin. Return kablosunda device monitoring’i devre dışı bırakın. Yerel 4466 ve 4467 portlarını boş tutun.
2. Linux masaüstü hesabı için anahtar tabanlı SSH alias oluşturun. Güvenmeden önce ana makine parmak izini bağımsız olarak doğrulayın. `ssh -o BatchMode=yes hub-host true` komutunun alias ile çalıştığını doğrulayın.
3. `setup/windows.example.json` dosyasını `scripts/local.json` olarak kopyalayın. Alias, kullanıcı ana dizinine göre Linux project path, sunucu IPv4 adresini ve tam güvenilir executable ile DLL yollarını ayarlayın. Yerel IPv4 adreslerini `sources` içindeki sayısal arayüz indekslerine eşlemek için `Get-NetIPAddress -AddressFamily IPv4` kullanın. İstemci başlatmadan önce seçilen doğrudan rotayı kontrol eder; rotaları veya VPN ayarlarını değiştirmez.
4. Köprüyü test edin ve **Audio Hub.cmd** dosyasını açın. Projeyi yalnızca güvenilen kullanıcıların yazabildiği özel bir dizinde tutun.

```powershell
powershell.exe -NoProfile -File .\scripts\ReturnBridge.ps1 -CheckOnly
```

</details>

**[Diğer cihazlar](docs/SETUP.md#android-and-ipad)** · Android, Bluetooth üzerinden Ubuntu’ya ses gönderebilir. iPad ve ev dışında dinleme seçenekleri araştırılıyor. Henüz mobil uygulama yok.

> [!WARNING]
> JackTrip sesi şifrelenmemiş UDP ile taşır. Yalnızca güvenilir bir yerel ağda kullanın ve bağlantı noktasını yönlendirmeyin. Denetimler SSH kullanır. Ayarları, anahtarları ve günlükleri gizli tutun.

## Katkı ve paylaşım

Önerilerinizi bekliyoruz. Kullanım, değişiklik ve paylaşım ücretsiz olmalıdır. Dağıtım veya hizmet sunumunda ilgili kaynak kodunu aynı koşullarla ücretsiz yayımlayın. Ücret alınamaz.

[Audio Hub Free Sharing License 1.0](LICENSE)

---

[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
