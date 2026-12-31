# Audio Hub

Readme: [English](README.md) · [Français](README.fr.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-Hant.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [Türkçe](README.tr.md) · [Español](README.es.md)

**Ubuntu ve Windows için tek kulaklık.** Kulaklığı Ubuntu’ya bağlı bırakın, iki bilgisayardaki uygulamaların sesini dinleyin ve gerektiğinde kulaklık mikrofonunu Windows ile paylaşın.

Bluetooth bağlantısını her bilgisayar değişikliğinde yeniden kurmanın yerine geçmemesi için bu sistemi kendi çalışma masasımda kullandığım şekilde oluşturdum. Çalışan kurulumunu paylaşıyorum; böylece donanımınızda yeniden kullanabilir, uyarlayabilir ve size neyin işe yaradığını söyleyebilirsiniz. [Paylaşım koşulları](LICENSE) kapsamında ücretsiz olarak geliştirebilirsiniz.

[Nasıl çalışır](#nasıl-çalışır) · [Kendi kurulumunuzu oluşturun](#kendi-kurulumunuzu-oluşturun) · [Android ve iPad](#android-ve-ipad) · [Yol haritası](#yol-haritası)

**[Sorun giderme ve ajan talimatları (İngilizce)](docs/FIRST-RUN.md)**

## Masaüstü kontrolleri

| Ubuntu server | Windows client |
| --- | --- |
| <picture><source media="(prefers-color-scheme: dark)" srcset="docs/linux-dark.png"><img src="docs/linux.png" width="370" alt="Bağlı oynatma ve mikrofon kapalı durumunu gösteren Ubuntu alıcı kontrolleri"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/windows-dark.png"><img src="docs/windows.png" width="370" alt="Bağlı oynatma ve mikrofon kapalı durumunu gösteren Windows istemci kontrolleri"></picture> |

Paneller her bilgisayarın kendi görünüm tercihini izler. Ekran görüntülerinde simüle edilmiş cihaz adları ve sayaçlar kullanılır. Rota, alıcı durumu ve paket sayaçlarını görmek için **Details** seçeneğini açın. Turuncu **Live** göstergesi, kulaklık mikrofonunun Windows ile paylaşıldığını gösterir.

<details>
<summary>Açık ve koyu ekran görüntülerini karşılaştırın</summary>

| Desktop | Light | Dark |
| --- | --- | --- |
| Ubuntu | <img src="docs/linux.png" width="290" alt="Ubuntu açık modu"> | <img src="docs/linux-dark.png" width="290" alt="Ubuntu koyu modu"> |
| Windows | <img src="docs/windows.png" width="290" alt="Windows açık modu"> | <img src="docs/windows-dark.png" width="290" alt="Windows koyu modu"> |

</details>

## Nasıl çalışır

**Ubuntu sunucudur.** Kulaklığı Bluetooth veya USB üzerinden Ubuntu’ya bağlayın. Ubuntu, bir JackTrip alıcısı çalıştırır ve gelen Windows sesini yerel Linux uygulamalarının sesiyle karıştırmak için PipeWire kullanır. Ubuntu paneli bu role **Linux receiver** adını verir.

**Windows istemcidir.** Ev ağınız üzerinden Ubuntu’ya JackTrip bağlantısını başlatır. Kulaklıkta duyulmasını istediğiniz bir Windows uygulamasının çıkışı olarak **CABLE Input** seçeneğini seçin. Kulaklığın mikrofonunu uygulama aracılığıyla kullanmak istiyorsanız o uygulamanın mikrofonu olarak **Line 1** seçeneğini seçin.

```mermaid
flowchart LR
    W["Windows client"] -->|Playback| U["Ubuntu server"]
    U -->|Mixed sound| H["Headset"]
    H -->|Microphone| U
    U -->|Mic enabled| W
    A["Android phone"] -. Optional Bluetooth media .-> U
    L["Linux apps"] --> U
```

İki panel SSH üzerinden kontrolü paylaşır. JackTrip sesi ayrı bir LAN bağlantısı üzerinden aktarır. Windows paneli çalışırken iki masaüstü bilgisayar da bağlantı isteyebilir. Ubuntu sunucusu kapalı olan Windows uygulamasını başlatamaz.

### İki sanal kablo neden gerekli

Sanal kablo, Windows içindeki bir yama kablosu gibi davranır. Uygulamalar bir uca ses gönderir ve başka bir uygulama diğer uçtan ses okur.

| Path | Route | Reason |
| --- | --- | --- |
| Windows playback | App → **CABLE Input** → **CABLE Output** → JackTrip → Ubuntu | İstemci, uygulamanın oynattığı sesi okumak için bir kayıt uç noktası gerektirir. CABLE Output masaüstü sesini taşır. |
| Headset microphone | Ubuntu → return bridge → **Line 1** playback → **Line 1** recording → Windows app | İkinci kablo mikrofonu ayrı tutar. CABLE Output seçeneğinin uygulama mikrofonu olarak kullanılması masaüstü sesinin bir çağrıya gönderilmesine yol açabilir. |

### Araçlar ve alternatifler

| Component used here | What it does | If you adapt the project |
| --- | --- | --- |
| [JackTrip](https://jacktrip.github.io/jacktrip/) ve `pipewire-jack` | Çift yönlü ağ sesi. JACK uyumluluk katmanı alıcı portlarını PipeWire’a açar. | Farklı bir ağ aktarımı yeni bir paket okuyucu, bağlantı kontrolü ve port eşlemesi gerektirir. |
| [VB-CABLE](https://vb-audio.com/Cable/) | Windows oynatma yolunu sağlar. | Mevcut giriş seçimini de değiştirmek koşuluyla loopback capture uygulaması bu sürücünün yerine kullanılabilir. |
| [Virtual Audio Cable Lite](https://vac.muzychenko.net/en/download.htm) | Bağımsız Line 1 mikrofon yolunu oluşturur. Sağlayıcı Lite sürümünü gelir elde etmeyen özel ev kullanımıyla sınırlar. | Başka amaçlarla kullanacaksanız sağlayıcının tam sürümünü veya ayrı lisanslı ikinci bir sanal kabloyu inceleyin. Bağlantıdan önce uç nokta adlarını kontrol edin. |
| [NAudio](https://github.com/naudio/NAudio) ve WASAPI | Windows köprüsü paketleri yeniden sıralar ve return sesini Line 1’e işler. Bu özellik, doğrudan işleme sırasında kesilmeler duyulduktan sonra eklenmiştir. | Farklı bir render arka ucu aynı uç nokta kontrollerini ve kesinti testlerini gerektirir. |
| [PipeWire](https://pipewire.org/), [WirePlumber](https://pipewire.pages.freedesktop.org/wireplumber/daemon/configuration/bluetooth.html) ve [BlueZ](https://www.bluez.org/) | Linux ses grafiği, yönlendirme politikası ve Bluetooth bağlantıları. | Eşzamanlı Bluetooth bağlantıları kesiliyorsa USB kulaklık veya uyumlu bir USB kulaklık alıcısı deneyin. |
| OpenSSH, Python, GTK, Tk ve Pillow | Kimliği doğrulanmış kontroller ve iki masaüstü paneli. | Başka bir UI geliştirirseniz kontrol trafiğini sesten ayırın. |

Bunlar bu kurulumda kullanılan bileşenlerdir. Alternatifler tasarım önerileridir. Mevcut launcher, `scripts/EnsureClient.ps1` ve `scripts/ReturnBridge.cs` içinde belirli sanal cihaz adlarını bekler. Uç noktaları değiştirirken her ikisini de güncelleyin ve iki yolu ayrı tutun.

## Günlük kullanım

İki masaüstünde de Audio Hub’u açın. Windows paneli çalışırken iki panelden biri bağlantıyı başlatabilir veya durdurabilir. Paneller Linux yönlendirme durumunu paylaşır. Oturum açma görevi gerekmez.

| Control | What happens |
| --- | --- |
| Connection | Korumalı alıcıyı ve Windows istemcisini başlatır. ON için karşı tarafla el sıkışma, LAN paket trafiği ve yeni bir Windows return raporu gerekir. |
| Playback | Kulaklığı bağlar ve Windows sesine izin verir. OFF bağlantıyı kaldırır ve eşitlemeden sonra çıkan PCM’i sessizliğe dönüştürür. Bağlantı açık kalır. |
| Microphone | Her iki bilgisayarda da tek tıklamayla mikrofon Windows ile paylaşılır. İlk başarılı paylaşımdan sonra aynı kulaklıkla yeniden bağlantı doğrulandığında mikrofon otomatik açılır. İptal etmek için mikrofonu kapatın, kulaklığı veya Listen on seçimini değiştirin ya da bağlantı yokken Saved düğmesine tıklayın. |
| Headset | Algılanan kulaklığı iki bilgisayardan da seçebilirsiniz. Auto, uygun olduğunda Linux varsayılanını tercih eder. |
| Close window | Windows pencereyi sistem tepsisine gizler. Geri açmak için simgeye tıklayın. Bağlantıyı kesip çıkmak için sağ tıklayıp **Exit** seçin. Linux pencereyi küçültür. Oynatma sürer ve bu pencerede açılan mikrofon kapanır. |
| Disconnect and exit | Paylaşılan ses oturumunu durdurur ve kapatma kontrollerinden sonra panelden çıkar. Diğer panel kullanılabilir durumda kalır. |

**Özel içerik çalmadan önce OFF olmasını bekleyin.** Kontroller düzenli olarak sorgulanır. SYNCING, göndericinin oynatma değişikliğini henüz doğrulamadığı anlamına gelir. CHECKING veya LINKED yolu doğrulanmadığını gösterir. Tamamen durdurmak için bağlantıyı kesin. Yüksek paket sayısı tek başına sesi anlaşılır kılmaz.

## Kendi kurulumunuzu oluşturun

Ubuntu ve aynı LAN üzerindeki bir Windows makinesiyle başlayın. Önce Linux kulaklığının tek başına çalışmasını sağlayın. İki masaüstü bileşenini aynı sürümden kurun. Yerel ayar dosyalarını Git dışında tutun.

### Gereksinimler

- Tercihen Ethernet üzerinden güvenilir, doğrudan IPv4 LAN. Ana bilgisayar ve yetkili istemci arayüzleri için sabit adresler ayırın. SSH komutları ve sayaçları taşır. JackTrip, 4464 portunda **şifrelenmemiş UDP sesi** taşır. Genel ağlardan uzak tutun ve bu portu internetten yönlendirmeyin.
- Linux masaüstünde kullanıcı systemd oturumu, GTK 3, Python 3.10+, Pillow 9.1+ (python3-pil), PyGObject, JACK ve PulseAudio uyumlu PipeWire, WirePlumber, JackTrip, OpenSSH server, Bash, util-linux, iproute2, nftables, iptables ve sudo gerekir. Guard, örnekteki kurulumla uyumlu nftables ve iptables yapılandırmasını hedefler. Kurulumdan önce uyumluluğu inceleyin.
- Windows üzerinde Python 3.10+ ve Tk, Pillow 9.1+ (`python -m pip install Pillow`), Windows PowerShell 5.1, OpenSSH client, RtAudio destekli JackTrip ve .NET Framework uyumlu güvenilir tek derleme NAudio DLL gerekir. Betikler köprüyü yerel olarak derler. Uyumluluğu aşağıdaki self-test ile doğrulayın.
- Yukarıdaki uç nokta adlarına sahip iki bağımsız sanal kablo gerekir. Örnek VB-CABLE ve Virtual Audio Cable Lite kullanır. Resmî paketleri kendi lisans koşullarına göre kullanın. Sürücü, ikili dosya veya üçüncü taraf lisansları dahil değildir.
- Her iki uçta da 48 kHz, stereo PCM16 ve paket başına 256 frame kullanılır. Linux sunucusu kurtarma için iki paket kopyası gönderir. Ağın bu büyük datagramları taşıdığını doğrulayın. Return bridge belirli JackTrip paket düzenini bekler.

### 1. Ubuntu sunucusunu kurun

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

### 2. Windows istemcisini kurun

1. Gereksinimleri kurun ve iki kabloyu 48 kHz stereo olarak yapılandırın. İstenen Windows uygulamalarını **CABLE Input** çıkışına yönlendirin. Return kablosunda device monitoring’i devre dışı bırakın. Yerel 4466 ve 4467 portlarını boş tutun.
2. Linux masaüstü hesabı için anahtar tabanlı SSH alias oluşturun. Güvenmeden önce ana makine parmak izini bağımsız olarak doğrulayın. `ssh -o BatchMode=yes hub-host true` komutunun alias ile çalıştığını doğrulayın.
3. `setup/windows.example.json` dosyasını `scripts/local.json` olarak kopyalayın. Alias, kullanıcı ana dizinine göre Linux project path, sunucu IPv4 adresini ve tam güvenilir executable ile DLL yollarını ayarlayın. Yerel IPv4 adreslerini `sources` içindeki sayısal arayüz indekslerine eşlemek için `Get-NetIPAddress -AddressFamily IPv4` kullanın. İstemci başlatmadan önce seçilen doğrudan rotayı kontrol eder; rotaları veya VPN ayarlarını değiştirmez.
4. Köprüyü test edin ve **Audio Hub.cmd** dosyasını açın. Projeyi yalnızca güvenilen kullanıcıların yazabildiği özel bir dizinde tutun.

```powershell
powershell.exe -NoProfile -File .\scripts\ReturnBridge.ps1 -CheckOnly
```

### 3. Her iki yönü kontrol edin

1. İki paneli açın. **Auto** veya istediğiniz kulaklığı seçin, ardından **Connection** seçeneğini açın. **Connected** durumunu bekleyin ve her iki bilgisayarda da **Details** seçeneğini kontrol edin.
2. Mikrofon kapalıyken düşük sesli Windows sesi oynatın. Önce Ubuntu’dan, sonra Windows’tan oynatmayı açıp kapatın. Sesin iki panelde nasıl değiştiğini doğrulayın.
3. Oynatmayı durdurun ve Windows uygulaması girişi olarak **Line 1** seçeneğini belirleyin. Mikrofonu açın ve uygulamanın giriş göstergesini kontrol edin. Mikrofonu tekrar kapatın. Windows device monitoring’i etkinleştirmeyin.

## Android ve iPad

### Evde Android

Telefonun Bluetooth ayarlarını kullanın. Bu yol Windows istemcisinden bağımsızdır. Bu sürümde Audio Hub mobil uygulaması veya mobil geçiş düğmesi yoktur.

1. Kulaklığı Ubuntu’ya bağlayın ve Ubuntu Sound settings içinde çıkış ve giriş olarak seçin. İlk çağrı testi için desteklenen bir USB kulaklık alıcısı tercih edin.
2. Ubuntu Bluetooth settings menüsünü açın ve telefonu Ubuntu bilgisayarıyla eşleştirin. İki cihazda eşleme kodunu doğrulayın.
3. Android’de **Connected devices** altında eşleştirilmiş bilgisayarın ayarlarını açın. Sunuluyorsa **Media audio** seçeneğini etkinleştirin. Düşük sesle bir şey oynatın ve telefon akışının Linux üzerinden kulaklığa ulaştığını doğrulayın. Çağrılar için kullanılabiliyorsa **Phone audio** seçeneğini etkinleştirin ve bilgisayarın çağrının Bluetooth cihazı olmasını sağlayın. Adlar ve seçenekler değişebilir. [Android Bluetooth help](https://support.google.com/android/answer/9769184?hl=en) bölümüne bakın.
4. Windows mikrofon paylaşımı kapalıyken rızası olan bir kişiyle kısa bir test çağrısı yapın. İki tarafın da birbirini duyduğunu doğrulayın ve sessize alma ayarını ayrı ayrı kontrol edin. Ubuntu’nun uygun Bluetooth rolleri ve ses yönlendirmesi olması gerekir. Manuel bağlantı eklemeden önce bağlantıları incelemek için `pw-link -l` komutunu kullanın.

**What worked here.** Android sesi PipeWire içinde görüldü. Telefon Bluetooth üzerinden Ubuntu’ya bağlanıp kulaklık USB alıcısını kullanırken çift yönlü çağrı çalıştı. Aynı kurulumda iki bağlantıda da Bluetooth kullanılması çağrı sesinde hatalara neden oldu. Yeniden bağlanma ve sessize alma davranışları hâlâ test edilmelidir. Masaüstü mikrofon anahtarı yalnızca Windows return yolunu kontrol eder. Telefon çağrıları için telefonun kendi sessize alma kontrolünü kullanın.

### iPad ve Mac

iPad ek bir medya kaynağı olabilir. Ubuntu uyumlu bir Bluetooth ses alıcısı sunuyorsa [Settings → Bluetooth on iPad](https://support.apple.com/en-gb/guide/ipad/ipad997da4cf/ipados) üzerinden eşleştirmeyi deneyin. Ubuntu’da gelen akışı kontrol edin. Uyumlü bir ses adaptörlü fiziksel hat girişini kullanmak başka bir deneme olabilir. iPad sesi, çağrıları ve kontrolleri test edilmemiştir. macOS ve MacBook desteği de test edilmemiştir.

## Yol haritası

**Evden uzakta dinleyin.** Gelecekteki bir Android listener, mobil veri veya başka bir Wi-Fi ağı üzerinden Ubuntu sunucusundan karışık ses alabilir. Kulaklık daha sonra doğrudan telefona bağlanır. Amaç, bir kayıt saklamadan canlı dinleme sağlamaktır.

- Yalnızca dinleme akışıyla başlayın. Ev sahibi hangi ev uygulamalarının paylaşılacağını seçsin ve oturumu iki uçtan da kapatabilsin.
- Açık cihaz yetkilendirmesi, şifreli aktarım, iptal ve belirgin bir akış göstergesi isteyin. Varsayılan olarak mikrofonları karışımın dışında bırakın.
- Mobil bant genişliği değişikliklerini, gecikmeyi, Bluetooth geçişini, pil kullanımını ve telefon ağ değişikliğinden sonraki otomatik kurtarmayı test edin.

Bu bir öneridir. Bugünkü istemci doğrudan LAN rotasını kontrol eder. Mevcut JackTrip portunu internete açmayın.

Diğer fikirler arasında iPad receiver, macOS client ve tercüme edilmiş kılavuzlar bulunuyor. Belgelere yardımcı olmak için [çeviri istemini](docs/TRANSLATION-PROMPT.md) inceleyin.

## Sorun giderme ve kaldırma

- Windows beklemesi, alıcının istemci için hazır olduğunu gösterir. Windows panelini, yapılandırılmış SSH aliasını, ses uç noktalarını ve doğrudan LAN rotasını kontrol edin. İlgisiz bir JackTrip işlemi başlangıcı engeller.
- Alıcı hatalarını görmek için `systemctl --user status audiohub-lan.service` ve `journalctl --user -u audiohub-lan.service` komutlarını çalıştırın. Hizmet guard’ı ve bir alıcıyı çalıştırır. Windows paneli bir istemciyi ve bir PowerShell köprüsünü yönetir. Mikrofon ayrıca geçici call-mode akışı ve iki PipeWire bağlantısı tutabilir.
- Missing ve recovered sayaçları return yolunu ifade eder. Boş gözlemler duyulabilir kesintileri değil, paketlerin geldiği anda kuyruktan okuma sayılarını gösterir. Trims, fazla kuyruk gecikmesini sınırlar. Yüksek kaliteli Bluetooth oynatma için mikrofonu kapalı tutun.
- Bir pencere çökse, oturumu kurtarmak için yeniden açın. SSH başarısız olursa Linux panelini kullanarak bağlantıyı kesin. Elle kapatmak için `systemctl --user stop audiohub-lan.service` komutunu çalıştırın. Anormal çıkıştan sonra kalan guard olup olmadığını kontrol edin. Yalnızca alıcı durduktan sonra kapatın.
- Kaldırmak için bağlantıyı kesin, iki panelden çıkın, user unit’i kaldırın ve user manager’ı yeniden yükleyin. Güvenlik duvarı temizliğini doğruladıktan sonra yönetici helper permission ve kurulu helper’ı kaldırmalıdır. Artık ihtiyaç kalmadığında proje klasörlerini silin.

## Kontrol arayüzünü geliştirme

İki launcher yerel GTK ve Tk widget’larını kullanır. `scripts/presentation.py` satırları, simgeleri, durum etiketlerini, onay kurallarını ve kapatma akışını tanımlar. `scripts/hub_ui.py` kontrol kanalını yönetir. UI testleri sentetik durumlar kullanır ve ses cihazlarına bağlanmaz.

```sh
python tests/test_presentation.py
python tests/preview.py preview.png
```

Linux üzerinde `python3` ve grafik oturumu veya `xvfb-run` kullanın. Windows preview helper, tek pencereyi yakalayabilen bir Pillow sürümü gerektirir. Masaüstü panelinin kendisi pencere yakalamaz.

## Geribildirim ve katkılar

Öneriler, düzeltmeler ve donanım uyumluluk raporları memnuniyetle karşılanır. İşletim sisteminizi, bağlantı türünü, beklediğiniz sonucu ve gerçekleşen sonucu paylaşın. Ekran görüntülerinden ve günlüklerden kimlik belirleyici ayrıntıları kaldırın. Küçük ve yeniden üretilebilir bir test özellikle yararlıdır.

## Gizlilik ve lisans

Makineye özgü ayarları, SSH anahtarlarını, günlükleri ve çalışma zamanı durumunu gizli tutun. Proje yerel yapılandırmayı ve üretilen dosyaları yok sayar. Değişiklikleri paylaşmadan önce staged dosyaları inceleyin. Köprü sesi bellekte işler. Line 1 alan uygulamaların kendi kayıt ve gizlilik ayarları vardır.

Bu sürüm [Audio Hub Free Sharing License 1.0](LICENSE) kapsamında **source-available** olarak sunulur. Ücretsiz kullanabilir, değiştirebilir ve paylaşabilirsiniz. Satamaz, erişim ücreti alamaz veya ücretli bir teklifin parçası yapamazsınız. Bir sürümü dağıtıyorsanız veya işlevini hizmet olarak sunuyorsanız, karşılık gelen kaynak kodunu aynı koşullar altında ücretsiz olarak yayınlamalısınız. Tamamen gizli tutulan kişisel değişikliklerin yayınlanması gerekmez.

Ücretsiz kullanım koşulu [Open Source Definition](https://opensource.org/osd) kapsamında değildir. Daha önce MIT altında dağıtılan kopyalar asıl koşullarını korur. Sürücüler ve diğer dış araçların ayrı lisansları vardır.

<br><br>
[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
