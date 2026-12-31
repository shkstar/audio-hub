<h1 align="center">Audio Hub</h1>
<p align="center"><strong>Unos auriculares, tres equipos.</strong></p>

[English](README.md) · [Français](README.fr.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-Hant.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [Türkçe](README.tr.md) · [Español](README.es.md)

Deja los auriculares conectados a Ubuntu. Escucha Windows y Linux a la vez y envía el micrófono a Windows o a un Mac configurado sin cambiar de conexión Bluetooth.

**[Instalación](docs/SETUP.md)** · [Primeros pasos](docs/FIRST-RUN.md) · [Mac y audio avanzado](docs/NATIVE.md)

| Ubuntu | Windows |
| :---: | :---: |
| <picture><source media="(prefers-color-scheme: dark)" srcset="docs/linux-dark.png"><img src="docs/linux.png" width="370" alt="Ubuntu · Audio Hub"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/windows-dark.png"><img src="docs/windows.png" width="370" alt="Windows · Audio Hub"></picture> |

<sub>Las capturas usan dispositivos simulados y se adaptan al tema del sistema.</sub>

## Unos auriculares para llamadas, dictado y lectura en voz alta

- **Participa en una reunión en Windows.** Deja los auriculares conectados a Ubuntu. Elige **Ubuntu** en **Listen on**, activa **Playback** y selecciona **Line 1** como micrófono en la aplicación. Comprueba que aparezca **Ubuntu → Windows 11** antes de activar **Microphone**.

- **Dicta una respuesta (voz a texto).** Usa el micrófono de los auriculares en Ubuntu, **Line 1** en Windows o **BlackHole 16ch** en un [Mac configurado](docs/NATIVE.md) (experimental). Inicia el dictado en tu aplicación. El micrófono solo se comparte con un equipo remoto a la vez.

- **Escucha un documento (texto a voz).** Activa la lectura en voz alta en tu aplicación. Escucha Ubuntu y Windows con los mismos auriculares. Para el Mac, usa **BlackHole 2ch** y **Advanced → Send to room** y activa **Listen here** en Ubuntu. Deja el micrófono apagado.

## Dónde escuchar

- **[Ubuntu](docs/SETUP.md#1-set-up-ubuntu)** · Conecta los auriculares aquí y mezcla el sonido local con Windows.
- **[Windows](docs/SETUP.md#2-set-up-windows)** · Comparte el audio del escritorio o selecciona **Line 1** como micrófono en una aplicación.
- **[macOS](docs/NATIVE.md)** · Controla ambos equipos. La entrada opcional con **BlackHole 16ch** aún requiere pruebas en un Mac real.

Configura Ubuntu y Windows en una red local de confianza. Abre ambos paneles, activa **Connection** y espera a ver **Connected**. Elige **Headset** y **Listen on**, y activa **Playback**.

> [!IMPORTANT]
> Un clic en **Microphone** comparte el audio de inmediato con el destino indicado. Tras el primer uso correcto se reactiva al verificar la próxima conexión. Apágalo o pulsa **Saved** para cancelar. Cambiar de auriculares o de destino de reproducción borra la preferencia.

<details>
<summary>Instalación · Ubuntu + Windows</summary>

Empieza con Ubuntu y un equipo Windows en la misma LAN. Haz que primero funcione correctamente el auricular en Linux por sí solo. Instala los dos componentes de escritorio usando la misma revisión. Mantén ambos archivos locales de configuración fuera de Git.

### Requisitos

- Una LAN IPv4 directa y confiable, preferiblemente Ethernet. Reserva direcciones estables para el equipo servidor y cada interfaz autorizada de cliente. SSH transporta comandos y contadores. JackTrip transporta **audio UDP sin cifrar** por el puerto 4464. Manténlo fuera de redes públicas y nunca reenvíes ese puerto desde Internet.
- Escritorio Linux con una sesión de sistema systemd de usuario, GTK 3, Python 3.10+, Pillow 9.1+ (python3-pil), PyGObject, PipeWire con compatibilidad JACK y PulseAudio, WirePlumber, JackTrip, servidor OpenSSH, Bash, util-linux, iproute2, nftables, iptables y sudo. El guard está diseñado para una configuración de nftables e iptables similar a la del ejemplo. Revisa la compatibilidad antes de instalar.
- Windows con Python 3.10+, incluido Tk, Pillow 9.1+ (`python -m pip install Pillow`), Windows PowerShell 5.1, cliente OpenSSH, JackTrip con soporte RtAudio y una DLL NAudio única y de confianza compatible con .NET Framework. Los scripts compilan el puente localmente. Verifica la compatibilidad con la prueba automática siguiente.
- Dos cables virtuales independientes con los nombres de puntos finales indicados arriba. El ejemplo usa VB-CABLE y Virtual Audio Cable Lite. Usa paquetes oficiales sujetos a sus propias licencias. No se incluyen controladores, binarios ni licencias de terceros.
- Ambos extremos usan 48 kHz, stereo PCM16 y 256 frames por paquete. El servidor Linux envía dos copias de cada paquete para recuperación. Comprueba que la red admite estos datagramas de mayor tamaño. El puente de retorno espera este formato concreto de paquetes JackTrip.

### 1. Ubuntu

1. Coloca el proyecto en `~/audio-hub`. Ejecuta el panel de escritorio como el usuario que inició sesión. Copia `setup/linux.example.json` a `scripts/local.json` y edita la copia.
2. Ejecuta `pw-link -i`, `pw-link -o` y `pactl list short sinks`. Define `bt` con el nombre exacto del sink Bluetooth, sin el sufijo del puerto. Define `usb` con un prefijo único de sink USB. Conserva intacto un marcador de ejemplo sin usar. El ejemplo espera puertos de reproducción stereo FL y FR y un puerto de captura mono correspondiente. Define `swb` solo si el auricular expone el perfil hands-free LC3-SWB esperado. Asigna cada dirección IPv4 de cliente a su etiqueta de red en `peers`.
3. Revisa `setup/audiohub-guard`. Un administrador debe instalar una copia independiente propiedad de root en `/usr/local/sbin/audiohub-guard`, con modo 0755, y editar las constantes fijas IFACE, SERVER y PEERS. PEERS es una tupla de Python con las direcciones de clientes permitidas. Conserva la coma final si solo hay una dirección. Deja en blanco la plantilla del repositorio. El helper valida rutas directas y modifica temporalmente el cortafuegos del equipo para el puerto del receptor.
4. Un administrador puede usar `visudo` para autorizar solo los siguientes tres comandos, sustituyendo USER por la cuenta de escritorio. Mantén el helper y sus directorios padre protegidos frente a escrituras del usuario. Nunca concedas sudo para un checkout ni para un shell de uso general.

```text
USER ALL=(root) NOPASSWD: /usr/local/sbin/audiohub-guard open, /usr/local/sbin/audiohub-guard status, /usr/local/sbin/audiohub-guard close
```

5. Instala la unidad de usuario bajo demanda y abre el panel. La unidad permanece deshabilitada al iniciar sesión. Si se mueve el proyecto, ajusta también ExecStart y la carpeta remota de Windows.

```sh
cd ~/audio-hub
mkdir -p ~/.config/systemd/user
install -m 0644 setup/audiohub-lan.service ~/.config/systemd/user/
systemctl --user daemon-reload
python3 tests/test_sync.py
python3 scripts/receiver-panel.py
```

### 2. Windows

1. Instala los requisitos y configura ambos cables para 48 kHz stereo. Dirige las aplicaciones de Windows deseadas a **CABLE Input**. Desactiva la monitorización del dispositivo en el cable de retorno. Mantén libres los puertos locales 4466 y 4467.
2. Configura un alias SSH basado en claves para la cuenta del escritorio Linux. Verifica la huella del equipo de forma independiente antes de confiar en ella. Confirma que `ssh -o BatchMode=yes hub-host true` funciona con tu alias.
3. Copia `setup/windows.example.json` a `scripts/local.json`. Configura el alias, la ruta del proyecto Linux relativa al directorio personal del usuario, la IPv4 del servidor y las rutas exactas y confiables del ejecutable y la DLL. Usa `Get-NetIPAddress -AddressFamily IPv4` para asignar las direcciones IPv4 locales a índices numéricos de interfaz en `sources`. El cliente verifica la ruta directa seleccionada antes de iniciar. Nunca reescribe rutas ni ajustes de VPN.
4. Prueba el puente y abre **Audio Hub.cmd**. Mantén el proyecto en un directorio privado que solo puedan escribir usuarios de confianza.

```powershell
powershell.exe -NoProfile -File .\scripts\ReturnBridge.ps1 -CheckOnly
```

</details>

**[Otros dispositivos](docs/SETUP.md#android-and-ipad)** · Android puede enviar audio a Ubuntu por Bluetooth. El iPad y la escucha fuera de casa siguen en estudio. Aún no hay aplicación móvil.

> [!WARNING]
> JackTrip transmite audio UDP sin cifrar. Usa una red local de confianza y no reenvíes el puerto. Los controles usan SSH. Mantén en privado la configuración, las claves y los registros.

## Contribuciones

Agradecemos las sugerencias. Puedes usar, modificar y compartir el código gratis. Al distribuirlo u ofrecerlo como servicio, publica el código correspondiente bajo las mismas condiciones. No se permite cobrar.

[Audio Hub Free Sharing License 1.0](LICENSE)

---

[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
