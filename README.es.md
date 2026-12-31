# Audio Hub

Readme: [English](README.md) · [Français](README.fr.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-Hant.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [Türkçe](README.tr.md) · [Español](README.es.md)

**Un auricular para Ubuntu y Windows.** Deja los auriculares conectados a Ubuntu, escucha las aplicaciones de cualquiera de los dos equipos y comparte el micrófono de los auriculares con Windows cuando lo necesites.

Lo hice para mi propio escritorio porque cambiar las conexiones Bluetooth cada vez que alternaba entre equipos me molestaba. Comparto una configuración que funciona para que puedas reutilizarla, adaptarla y contarnos qué ocurre con tu hardware. Puedes crear derivados gratuitamente bajo las [condiciones de uso compartido](LICENSE).

[Cómo funciona](#cómo-funciona) · [Crea tu propia instalación](#crea-tu-propia-instalación) · [Android y iPad](#android-y-ipad) · [Hoja de ruta](#hoja-de-ruta)

**[Guía de diagnóstico e instrucciones para tu agente (en inglés)](docs/FIRST-RUN.md)**

## Controles de escritorio

| Ubuntu server | Windows client |
| --- | --- |
| <picture><source media="(prefers-color-scheme: dark)" srcset="docs/linux-dark.png"><img src="docs/linux.png" width="370" alt="Controles del receptor de Ubuntu con reproducción conectada y el micrófono desactivado"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/windows-dark.png"><img src="docs/windows.png" width="370" alt="Controles del cliente de Windows con reproducción conectada y el micrófono desactivado"></picture> |

Los paneles siguen la preferencia de apariencia de cada equipo. Las capturas usan nombres de dispositivo y contadores simulados. Abre **Details** para ver la ruta, el estado del receptor y los contadores de paquetes. Un indicador naranja **Live** significa que el micrófono de los auriculares se está compartiendo con Windows.

<details>
<summary>Comparar capturas en modo claro y oscuro</summary>

| Desktop | Light | Dark |
| --- | --- | --- |
| Ubuntu | <img src="docs/linux.png" width="290" alt="Ubuntu en modo claro"> | <img src="docs/linux-dark.png" width="290" alt="Ubuntu en modo oscuro"> |
| Windows | <img src="docs/windows.png" width="290" alt="Windows en modo claro"> | <img src="docs/windows-dark.png" width="290" alt="Windows en modo oscuro"> |

</details>

## Cómo funciona

**Ubuntu es el servidor.** Conecta los auriculares a Ubuntu mediante Bluetooth o USB. Ubuntu ejecuta un receptor JackTrip y usa PipeWire para mezclar el sonido entrante de Windows con las aplicaciones locales de Linux. El panel de Ubuntu llama a esta función **Linux receiver**.

**Windows es el cliente.** Inicia la conexión JackTrip con Ubuntu a través de la red doméstica. Elige **CABLE Input** como salida de una aplicación de Windows cuyo sonido quieras escuchar en los auriculares. Elige **Line 1** como micrófono de esa aplicación si quieres hablar a través de los auriculares.

```mermaid
flowchart LR
    W["Windows client"] -->|Playback| U["Ubuntu server"]
    U -->|Mixed sound| H["Headset"]
    H -->|Microphone| U
    U -->|Mic enabled| W
    A["Android phone"] -. Optional Bluetooth media .-> U
    L["Linux apps"] --> U
```

Los dos paneles comparten el control mediante SSH. JackTrip transporta el sonido por una conexión LAN independiente. Cualquiera de los dos equipos puede solicitar una conexión mientras el panel de Windows esté funcionando. El servidor Ubuntu no puede iniciar una aplicación de Windows que esté cerrada.

### Por qué hay dos cables virtuales

Un cable virtual actúa como un cable de conexión dentro de Windows. Las aplicaciones reproducen sonido por un extremo y otra aplicación lee el otro extremo.

| Path | Route | Reason |
| --- | --- | --- |
| Windows playback | App → **CABLE Input** → **CABLE Output** → JackTrip → Ubuntu | El cliente necesita un punto de captura para leer lo que reproduce una aplicación. CABLE Output transporta el audio del escritorio. |
| Headset microphone | Ubuntu → return bridge → **Line 1** playback → **Line 1** recording → Windows app | El segundo cable mantiene separado el micrófono. Elegir CABLE Output como micrófono de una aplicación puede enviar el sonido del escritorio a una llamada. |

### Herramientas y alternativas

| Component used here | What it does | If you adapt the project |
| --- | --- | --- |
| [JackTrip](https://jacktrip.github.io/jacktrip/) y `pipewire-jack` | Audio de red bidirecional. La capa de compatibilidad JACK expone los puertos del receptor a PipeWire. | Otro transporte de red necesita un nuevo lector de paquetes, comprobaciones de conexión y asignación de puertos. |
| [VB-CABLE](https://vb-audio.com/Cable/) | Proporciona la ruta de reproducción de Windows. | Una implementación de captura de bucle puede sustituir este controlador si también se reemplaza la selección de entrada actual. |
| [Virtual Audio Cable Lite](https://vac.muzychenko.net/en/download.htm) | Crea la ruta independiente de micrófono Line 1. El fabricante limita Lite al uso doméstico privado que no genere ingresos. | Para otros usos, consulta la versión completa del fabricante o un segundo cable virtual con licencia independiente. Comprueba los nombres de los puntos finales antes de conectar. |
| [NAudio](https://github.com/naudio/NAudio) y WASAPI | El puente de Windows reordena los paquetes y procesa la respuesta hacia Line 1. Se añadió después de detectar cortes con el procesamiento directo. | Otro backend de procesamiento necesita las mismas comprobaciones de puntos finales y pruebas de cortes. |
| [PipeWire](https://pipewire.org/), [WirePlumber](https://pipewire.pages.freedesktop.org/wireplumber/daemon/configuration/bluetooth.html) y [BlueZ](https://www.bluez.org/) | Gráfico de audio, política de rutas y conexiones Bluetooth de Linux. | Prueba unos auriculares USB o un receptor USB compatible si los enlaces Bluetooth simultáneos se interrumpen. |
| OpenSSH, Python, GTK, Tk y Pillow | Controles autenticados y los dos paneles de escritorio. | Mantén separado el tráfico de control del audio si construyes otra interfaz. |

Estos son los componentes usados en esta configuración. Las alternativas son sugerencias de diseño. El launcher actual espera nombres concretos de dispositivos virtuales en `scripts/EnsureClient.ps1` y `scripts/ReturnBridge.cs`. Actualiza ambos al cambiar los puntos finales y mantén separadas las dos rutas.

## Uso diario

Abre Audio Hub en ambos equipos. Cualquiera de los paneles puede iniciar o detener la conexión mientras el panel de Windows esté activo. Los paneles comparten el estado de rutas de Linux. No se necesita una tarea de inicio de sesión.

| Control | What happens |
| --- | --- |
| Connection | Inicia el receptor protegido y el cliente de Windows. ON requiere el protocolo de enlace con el equipo, actividad de paquetes LAN y un informe reciente de retorno de Windows. |
| Playback | Conecta los auriculares y permite el audio de Windows. OFF desconecta la ruta y sustituye el PCM saliente por silencio después de la sincronización. La conexión permanece abierta. |
| Microphone | Un clic en cualquiera de los equipos comparte el micrófono con Windows. Tras activarlo, se reanuda al verificar la reconexión con los mismos auriculares. Para cancelarlo, apágalo, cambia los auriculares o Listen on, o pulsa Saved sin conexión. |
| Headset | Elige los auriculares detectados desde cualquiera de los equipos. Auto prioriza la salida predeterminada de Linux si es compatible. |
| Close window | Windows oculta el panel en la bandeja del sistema. Pulsa el icono para restaurarlo o haz clic derecho y elige **Exit** para desconectar y salir. Linux minimiza la ventana. La reproducción continúa y se libera el micrófono activado aquí. |
| Disconnect and exit | Detiene la sesión de audio compartida y sale de ese panel después de comprobar el cierre. El otro panel permanece disponible. |

**Espera a OFF antes de reproducir contenido privado.** Los controles se consultan periódicamente. SYNCING significa que el remitente aún no ha confirmado el cambio de reproducción. CHECKING o LINKED significa que la ruta no está verificada. Desconecta para detenerlo completamente. Una buena cifra de paquetes no garantiza por sí sola que el habla sea inteligible.

## Crea tu propia instalación

Empieza con Ubuntu y un equipo Windows en la misma LAN. Haz que primero funcione correctamente el auricular en Linux por sí solo. Instala los dos componentes de escritorio usando la misma revisión. Mantén ambos archivos locales de configuración fuera de Git.

### Requisitos

- Una LAN IPv4 directa y confiable, preferiblemente Ethernet. Reserva direcciones estables para el equipo servidor y cada interfaz autorizada de cliente. SSH transporta comandos y contadores. JackTrip transporta **audio UDP sin cifrar** por el puerto 4464. Manténlo fuera de redes públicas y nunca reenvíes ese puerto desde Internet.
- Escritorio Linux con una sesión de sistema systemd de usuario, GTK 3, Python 3.10+, Pillow 9.1+ (python3-pil), PyGObject, PipeWire con compatibilidad JACK y PulseAudio, WirePlumber, JackTrip, servidor OpenSSH, Bash, util-linux, iproute2, nftables, iptables y sudo. El guard está diseñado para una configuración de nftables e iptables similar a la del ejemplo. Revisa la compatibilidad antes de instalar.
- Windows con Python 3.10+, incluido Tk, Pillow 9.1+ (`python -m pip install Pillow`), Windows PowerShell 5.1, cliente OpenSSH, JackTrip con soporte RtAudio y una DLL NAudio única y de confianza compatible con .NET Framework. Los scripts compilan el puente localmente. Verifica la compatibilidad con la prueba automática siguiente.
- Dos cables virtuales independientes con los nombres de puntos finales indicados arriba. El ejemplo usa VB-CABLE y Virtual Audio Cable Lite. Usa paquetes oficiales sujetos a sus propias licencias. No se incluyen controladores, binarios ni licencias de terceros.
- Ambos extremos usan 48 kHz, stereo PCM16 y 256 frames por paquete. El servidor Linux envía dos copias de cada paquete para recuperación. Comprueba que la red admite estos datagramas de mayor tamaño. El puente de retorno espera este formato concreto de paquetes JackTrip.

### 1. Configura el servidor Ubuntu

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

### 2. Configura el cliente Windows

1. Instala los requisitos y configura ambos cables para 48 kHz stereo. Dirige las aplicaciones de Windows deseadas a **CABLE Input**. Desactiva la monitorización del dispositivo en el cable de retorno. Mantén libres los puertos locales 4466 y 4467.
2. Configura un alias SSH basado en claves para la cuenta del escritorio Linux. Verifica la huella del equipo de forma independiente antes de confiar en ella. Confirma que `ssh -o BatchMode=yes hub-host true` funciona con tu alias.
3. Copia `setup/windows.example.json` a `scripts/local.json`. Configura el alias, la ruta del proyecto Linux relativa al directorio personal del usuario, la IPv4 del servidor y las rutas exactas y confiables del ejecutable y la DLL. Usa `Get-NetIPAddress -AddressFamily IPv4` para asignar las direcciones IPv4 locales a índices numéricos de interfaz en `sources`. El cliente verifica la ruta directa seleccionada antes de iniciar. Nunca reescribe rutas ni ajustes de VPN.
4. Prueba el puente y abre **Audio Hub.cmd**. Mantén el proyecto en un directorio privado que solo puedan escribir usuarios de confianza.

```powershell
powershell.exe -NoProfile -File .\scripts\ReturnBridge.ps1 -CheckOnly
```

### 3. Comprueba ambas direcciones

1. Abre ambos paneles. Selecciona **Auto** o los auriculares deseados y activa **Connection**. Espera a **Connected** y consulta **Details** en ambos equipos.
2. Con el micrófono desactivado, reproduce audio bajo de Windows. Activa la reproducción desde Ubuntu y luego desde Windows. Confirma que el sonido sigue ambos paneles.
3. Detén la reproducción y selecciona **Line 1** como entrada de una aplicación de Windows. Activa el micrófono y consulta el medidor de entrada de la aplicación. Vuelve a desactivar el micrófono. Evita activar la monitorización del dispositivo en Windows.

## Android y iPad

### Android en casa

Usa los ajustes Bluetooth del teléfono. Esta ruta es independiente del cliente Windows. No existe una aplicación móvil de Audio Hub ni un control móvil en esta versión.

1. Conecta los auriculares a Ubuntu y selecciónalos como salida y entrada en Ubuntu Sound settings. Para una primera prueba de llamada, utiliza preferiblemente un receptor USB compatible.
2. Abre Ubuntu Bluetooth settings y empareja el teléfono con el equipo Ubuntu. Confirma el código de emparejamiento en ambos dispositivos.
3. En Android, abre los ajustes del equipo emparejado en **Connected devices**. Activa **Media audio** si aparece. Reproduce algo a volumen bajo y comprueba que el flujo del teléfono llegue a los auriculares mediante Linux. Para llamadas, activa **Phone audio** si está disponible y selecciona el equipo como dispositivo Bluetooth de la llamada. Los nombres y las opciones varían. Consulta [Android Bluetooth help](https://support.google.com/android/answer/9769184?hl=en).
4. Con el uso compartido del micrófono de Windows desactivado, haz una breve llamada de prueba con una persona que haya dado su consentimiento. Confirma que ambos pueden oírse y revisa por separado el silencio. Ubuntu necesita los roles Bluetooth y las rutas de audio adecuados. Usa `pw-link -l` para inspeccionar las conexiones antes de añadir enlaces manuales.

**What worked here.** El audio de Android apareció en PipeWire. Una llamada bidireccional funcionó con el teléfono conectado a Ubuntu por Bluetooth y los auriculares usando su receptor USB. El uso de Bluetooth para ambos enlaces provocó fallos de audio de llamada en la misma configuración. El reconectado y el comportamiento del silencio todavía deben probarse. El interruptor del micrófono del escritorio solo controla el retorno de Windows. Usa el control de silencio propio del teléfono para llamadas telefónicas.

### iPad y Mac

Un iPad puede ser una fuente multimedia adicional. Si Ubuntu anuncia un receptor de audio Bluetooth compatible, prueba a emparejarlo desde [Settings → Bluetooth on iPad](https://support.apple.com/en-gb/guide/ipad/ipad997da4cf/ipados). Comprueba si llega una reproducción entrante a Ubuntu. Otra posibilidad es usar una entrada de línea física con un adaptador de audio compatible. El audio, las llamadas y los controles del iPad no han sido probados. Tampoco se han probado macOS ni MacBook.

## Hoja de ruta

**Escucha fuera de casa.** Un futuro Android listener podría recibir una mezcla del servidor Ubuntu mediante datos móviles o otra red Wi-Fi. Los auriculares se conectarían directamente al teléfono. La idea es escuchar en vivo sin almacenar una grabación.

- Empieza con una reproducción exclusiva de escucha. Permite que el propietario elija qué aplicaciones domésticas se compartan y detenga la sesión desde cualquiera de los extremos.
- Exige autorización explícita del dispositivo, transporte cifrado, revocación y un indicador visible de transmisión. Deja los micrófonos fuera de la mezcla de forma predeterminada.
- Prueba cambios de ancho de banda móvil, retraso, transferencia Bluetooth, consumo de batería y recuperación automática cuando el teléfono cambia de red.

Esta es una propuesta. El cliente actual busca una ruta LAN directa. No expongas a Internet el puerto JackTrip actual.

Otras ideas son un iPad receiver, un macOS client y guías traducidas. Consulta la [guía de traducción](docs/TRANSLATION-PROMPT.md) para ayudar con la documentación.

## Solución de problemas y desinstalación

- La espera de Windows significa que el receptor está listo para aceptar un cliente. Comprueba el panel de Windows, el alias SSH configurado, los puntos finales de audio y la ruta LAN directa. Un proceso JackTrip ajeno bloquea el inicio.
- Ejecuta `systemctl --user status audiohub-lan.service` y `journalctl --user -u audiohub-lan.service` para ver errores del receptor. El servicio ejecuta el guard y un receptor. El panel de Windows gestiona un cliente y un puente de PowerShell. El micrófono también puede mantener una reproducción temporal en call-mode y dos enlaces PipeWire.
- Los contadores Missing y recovered hacen referencia a la ruta de retorno. Las observaciones vacías cuentan lecturas de cola cuando llegan paquetes, no medidas de cortes audibles. Trims limita el exceso de retraso en cola. Mantén el micrófono desactivado para una reproducción Bluetooth de alta calidad.
- Si una ventana falla, vuelve a abrirla para recuperar la sesión. Si SSH falla, usa el panel Linux para desconectar. Para cerrar manualmente, ejecuta `systemctl --user stop audiohub-lan.service`. Comprueba si queda algún guard después de una salida anormal. Ciérralo solo después de detener el receptor.
- Para desinstalar, desconecta, sal de ambos paneles, elimina la unidad de usuario y recarga el gestor de usuario. Pide al administrador que elimine el permiso del helper y el helper instalado después de confirmar la limpieza del cortafuegos. Elimina las carpetas del proyecto cuando ya no sean necesarias.

## Desarrollo de los controles

Los dos launchers usan widgets nativos GTK y Tk. `scripts/presentation.py` define las filas, iconos, etiquetas de estado, reglas de confirmación y flujo de cierre. `scripts/hub_ui.py` gestiona el canal de control. Las pruebas de interfaz usan estados sintéticos y nunca se conectan a dispositivos de audio.

```sh
python tests/test_presentation.py
python tests/preview.py preview.png
```

En Linux usa `python3` y una sesión gráfica o `xvfb-run`. El helper de vista previa de Windows necesita una versión de Pillow que admita capturar una ventana individual. El propio panel de escritorio no captura ventanas.

## Comentarios y contribuciones

Se agradecen sugerencias, correcciones e informes de compatibilidad de hardware. Indica tu sistema operativo, el tipo de conexión, qué esperabas y qué ocurrió. Elimina los datos identificativos de las capturas y los registros. Una prueba reproducible y pequeña resulta especialmente útil.

## Privacidad y licencia

Mantén privados la configuración específica del equipo, las claves SSH, los registros y el estado de ejecución. El proyecto ignora la configuración local y los artefactos generados. Revisa los archivos preparados antes de compartir cambios. El puente procesa el audio en memoria. Las aplicaciones que reciben Line 1 tienen sus propias opciones de grabación y privacidad.

Esta versión está disponible bajo una licencia de **source-available** según la [Audio Hub Free Sharing License 1.0](LICENSE). Puedes utilizarla, modificarla y compartirla sin coste. No puedes venderla, cobrar por el acceso ni incluirla en una oferta de pago. Si distribuyes una versión u ofreces su funcionalidad como servicio, publica el código fuente correspondiente gratuitamente bajo las mismas condiciones. Los cambios personales que permanezcan completamente privados no requieren publicación.

La condición de gratuidad queda fuera de la [Open Source Definition](https://opensource.org/osd). Las copias anteriores distribuidas bajo MIT conservan sus términos originales. Los controladores y otras herramientas externas tienen licencias independientes.

<br><br>
[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
