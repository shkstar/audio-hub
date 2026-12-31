<h1 align="center">Audio Hub</h1>
<p align="center"><strong>Un casque, trois ordinateurs.</strong></p>

[English](README.md) · [Français](README.fr.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-Hant.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [Türkçe](README.tr.md) · [Español](README.es.md)

Gardez le casque connecté à Ubuntu pour écouter Windows et Linux ensemble. Envoyez le micro vers Windows ou un Mac configuré sans changer de connexion Bluetooth.

**[Installation](docs/SETUP.md)** · [Premier démarrage](docs/FIRST-RUN.md) · [Mac et audio avancé](docs/NATIVE.md)

| Ubuntu | Windows |
| :---: | :---: |
| <picture><source media="(prefers-color-scheme: dark)" srcset="docs/linux-dark.png"><img src="docs/linux.png" width="370" alt="Ubuntu · Audio Hub"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/windows-dark.png"><img src="docs/windows.png" width="370" alt="Windows · Audio Hub"></picture> |

<sub>Les captures utilisent des appareils fictifs et suivent le thème du système.</sub>

## Un casque pour les appels, la dictée et la lecture à voix haute

- **Participez à une réunion sous Windows.** Laissez le casque connecté à Ubuntu. Choisissez **Ubuntu** dans **Listen on**, activez **Playback** et sélectionnez **Line 1** comme micro dans l’application. Vérifiez que **Ubuntu → Windows 11** s’affiche avant d’activer **Microphone**.

- **Dictez une réponse (reconnaissance vocale).** Sélectionnez le micro du casque sous Ubuntu, **Line 1** sous Windows ou **BlackHole 16ch** sur un [Mac configuré](docs/NATIVE.md) (expérimental). Lancez la dictée dans votre application. Le micro ne peut être partagé qu’avec un ordinateur distant à la fois.

- **Écoutez un document (synthèse vocale).** Lancez la lecture à voix haute dans votre application. Le même casque diffuse les voix d’Ubuntu et de Windows. Pour le Mac, utilisez **BlackHole 2ch** et **Advanced → Send to room**, puis activez **Listen here** sous Ubuntu. Laissez le micro éteint.

## Où écouter

- **[Ubuntu](docs/SETUP.md#1-set-up-ubuntu)** · Branchez le casque ici et mélangez le son local avec celui de Windows.
- **[Windows](docs/SETUP.md#2-set-up-windows)** · Partagez le son du bureau ou choisissez **Line 1** comme micro dans une application.
- **[macOS](docs/NATIVE.md)** · Pilotez les deux ordinateurs. Le retour micro via **BlackHole 16ch** reste à tester sur Mac.

Sur un réseau local de confiance, configurez Ubuntu et Windows. Ouvrez les deux panneaux, activez **Connection** et attendez **Connected**. Choisissez **Headset**, puis **Listen on** et activez **Playback**.

> [!IMPORTANT]
> Un clic sur **Microphone** envoie immédiatement le son à la destination affichée. Après un premier succès, le partage reprend à la prochaine connexion vérifiée. Désactivez le micro ou cliquez sur **Saved** pour annuler. Changer de casque ou de destination de lecture efface ce choix.

<details>
<summary>Installation · Ubuntu + Windows</summary>

Commencez avec Ubuntu et un ordinateur Windows sur le même LAN. Faites d’abord fonctionner le casque Linux seul. Installez les deux composants de bureau à partir de la même révision. Conservez les deux fichiers de paramètres locaux hors de Git.

### Prérequis

- Un réseau IPv4 LAN direct de confiance, de préférence Ethernet. Réservez des adresses stables pour l’hôte et chaque interface cliente autorisée. SSH transporte les commandes et les compteurs. JackTrip transporte **de l’audio UDP non chiffré** sur le port 4464. Gardez-le hors des réseaux publics et ne transférez jamais ce port depuis Internet.
- Un bureau Linux avec une session utilisateur systemd, GTK 3, Python 3.10+, Pillow 9.1+ (python3-pil), PyGObject, PipeWire avec JACK et la compatibilité PulseAudio, WirePlumber, JackTrip, un serveur OpenSSH, Bash, util-linux, iproute2, nftables, iptables et sudo. Le garde cible une configuration nftables et iptables similaire à celle utilisée par l’exemple. Vérifiez la compatibilité avant l’installation.
- Windows avec Python 3.10+ incluant Tk, Pillow 9.1+ (`python -m pip install Pillow`), Windows PowerShell 5.1, le client OpenSSH, JackTrip avec prise en charge de RtAudio et une DLL NAudio à assemblage unique compatible avec .NET Framework et de confiance. Les scripts compilent le pont localement. Vérifiez la compatibilité avec l’autotest ci-dessous.
- Deux câbles virtuels indépendants avec les noms de points de terminaison indiqués ci-dessus. L’exemple utilise VB-CABLE et Virtual Audio Cable Lite. Utilisez les paquets officiels dans les conditions de leurs licences respectives. Aucun pilote, binaire ou licence tiers n’est fourni.
- Les deux extrémités utilisent 48 kHz, du PCM16 stéréo et 256 trames par paquet. Le serveur Linux envoie deux copies de paquets pour la récupération. Vérifiez que le réseau transporte ces datagrammes plus volumineux. Le pont de retour attend cette disposition exacte des paquets JackTrip.

### 1. Ubuntu

1. Placez le projet dans `~/audio-hub`. Exécutez le panneau de bureau avec l’utilisateur connecté. Copiez `setup/linux.example.json` vers `scripts/local.json` et modifiez la copie.
2. Exécutez `pw-link -i`, `pw-link -o` et `pactl list short sinks`. Définissez `bt` avec le nom exact du sink Bluetooth sans son suffixe de port. Définissez `usb` avec un préfixe unique de sink USB. Conservez intact un texte de remplacement d’exemple inutilisé. L’exemple attend des ports de lecture stéréo FL et FR et un port de capture mono correspondant. Définissez `swb` uniquement pour un casque qui expose le profil mains libres LC3-SWB attendu. Associez chaque adresse IPv4 cliente à son libellé réseau dans `peers`.
3. Examinez `setup/audiohub-guard`. Un administrateur doit installer une copie distincte détenue par root dans `/usr/local/sbin/audiohub-guard`, mode 0755, puis modifier les constantes fixes IFACE, SERVER et PEERS. PEERS est un tuple Python contenant les adresses clientes autorisées. Conservez la virgule finale pour une seule adresse. Laissez le modèle du dépôt vide. Le programme auxiliaire valide les routes directes et modifie temporairement le pare-feu de l’hôte pour le port du récepteur.
4. Un administrateur peut utiliser `visudo` pour autoriser uniquement les trois commandes suivantes, en remplaçant USER par le compte de bureau. Conservez le programme auxiliaire et ses répertoires parents protégés contre les modifications par l’utilisateur. N’accordez jamais sudo pour un checkout ou un shell à usage général.

```text
USER ALL=(root) NOPASSWD: /usr/local/sbin/audiohub-guard open, /usr/local/sbin/audiohub-guard status, /usr/local/sbin/audiohub-guard close
```

5. Installez l’unité utilisateur à la demande et démarrez le panneau. L’unité reste désactivée à la connexion. Si le projet est déplacé, ajustez ensemble ExecStart et le dossier distant Windows.

```sh
cd ~/audio-hub
mkdir -p ~/.config/systemd/user
install -m 0644 setup/audiohub-lan.service ~/.config/systemd/user/
systemctl --user daemon-reload
python3 tests/test_sync.py
python3 scripts/receiver-panel.py
```

### 2. Windows

1. Installez les prérequis et configurez les deux câbles pour la stéréo à 48 kHz. Acheminez les applications Windows souhaitées vers **CABLE Input**. Désactivez la surveillance de l’appareil sur le câble de retour. Gardez les ports locaux 4466 et 4467 libres.
2. Configurez un alias SSH basé sur une clé pour le compte du bureau Linux. Vérifiez indépendamment l’empreinte de l’hôte avant de lui faire confiance. Confirmez que `ssh -o BatchMode=yes hub-host true` fonctionne avec votre alias.
3. Copiez `setup/windows.example.json` vers `scripts/local.json`. Définissez l’alias, le chemin du projet Linux relatif au dossier personnel de l’utilisateur, l’adresse IPv4 du serveur ainsi que les chemins exacts de l’exécutable et de la DLL de confiance. Utilisez `Get-NetIPAddress -AddressFamily IPv4` pour associer les adresses IPv4 locales aux index numériques d’interface dans `sources`. Le client vérifie l’itinéraire direct sélectionné avant de démarrer. Il ne réécrit jamais les routes ni les paramètres VPN.
4. Testez le pont et ouvrez **Audio Hub.cmd**. Conservez le projet dans un dossier privé accessible en écriture uniquement aux utilisateurs de confiance.

```powershell
powershell.exe -NoProfile -File .\scripts\ReturnBridge.ps1 -CheckOnly
```

</details>

**[Autres appareils](docs/SETUP.md#android-and-ipad)** · Android peut envoyer le son à Ubuntu par Bluetooth. L’iPad et l’écoute à distance restent à explorer. Aucune application mobile pour le moment.

> [!WARNING]
> JackTrip utilise un flux UDP non chiffré. Gardez-le sur un réseau local de confiance sans redirection de port. Les commandes passent par SSH. Gardez les paramètres, clés et journaux privés.

## Contributions

Vos suggestions sont les bienvenues. Utilisation, adaptation et partage gratuits uniquement. Toute distribution ou offre de service impose la publication gratuite du code correspondant sous les mêmes conditions.

[Audio Hub Free Sharing License 1.0](LICENSE)

---

[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
