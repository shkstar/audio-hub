# Audio Hub

Readme : [English](README.md) · [Français](README.fr.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-Hant.md) · [Русский](README.ru.md) · [日本語](README.ja.md) · [Türkçe](README.tr.md) · [Español](README.es.md)

**Un seul casque pour Ubuntu et Windows.** Laissez le casque connecté à Ubuntu, écoutez les applications sur l’un ou l’autre ordinateur et partagez le microphone du casque avec Windows lorsque vous en avez besoin.

J’ai créé cette configuration pour mon propre bureau, car la reconnexion Bluetooth à chaque changement d’ordinateur gênait mon travail. Je partage cette configuration éprouvée afin que vous puissiez la réutiliser, l’adapter et me dire ce qui fonctionne avec votre matériel. Vous pouvez l’améliorer gratuitement dans le respect des [conditions de partage](LICENSE).

[Comment cela fonctionne](#comment-cela-fonctionne) · [Construire votre propre configuration](#construire-votre-propre-configuration) · [Android et iPad](#android-et-ipad) · [Feuille de route](#feuille-de-route)

**[Dépannage et consignes pour votre agent (en anglais)](docs/FIRST-RUN.md)**

## Contrôles du bureau

| Serveur Ubuntu | Client Windows |
| --- | --- |
| <picture><source media="(prefers-color-scheme: dark)" srcset="docs/linux-dark.png"><img src="docs/linux.png" width="370" alt="Contrôles du récepteur Ubuntu affichant une lecture connectée et le microphone désactivé"></picture> | <picture><source media="(prefers-color-scheme: dark)" srcset="docs/windows-dark.png"><img src="docs/windows.png" width="370" alt="Contrôles du client Windows affichant une lecture connectée et le microphone désactivé"></picture> |

Les panneaux suivent les préférences d’apparence propres à chaque ordinateur. Les captures utilisent des noms d’appareil et des compteurs simulés. Ouvrez **Details** pour consulter l’itinéraire, l’état du récepteur et les compteurs de paquets. Un indicateur orange **Live** signifie que le microphone du casque est partagé avec Windows.

<details>
<summary>Comparer les captures en mode clair et sombre</summary>

| Bureau | Clair | Sombre |
| --- | --- | --- |
| Ubuntu | <img src="docs/linux.png" width="290" alt="Ubuntu en mode clair"> | <img src="docs/linux-dark.png" width="290" alt="Ubuntu en mode sombre"> |
| Windows | <img src="docs/windows.png" width="290" alt="Windows en mode clair"> | <img src="docs/windows-dark.png" width="290" alt="Windows en mode sombre"> |

</details>

## Comment cela fonctionne

**Ubuntu est le serveur.** Connectez le casque à Ubuntu par Bluetooth ou USB. Ubuntu exécute un récepteur JackTrip et utilise PipeWire pour mélanger le son Windows entrant avec les applications Linux locales. Le panneau Ubuntu nomme ce rôle **Linux receiver**.

**Windows est le client.** Il démarre la connexion JackTrip vers Ubuntu sur votre réseau domestique. Choisissez **CABLE Input** comme sortie d’une application Windows dont vous voulez entendre le son dans le casque. Choisissez **Line 1** comme microphone de cette application si vous voulez parler via le casque.

```mermaid
flowchart LR
    W["Windows client"] -->|Playback| U["Ubuntu server"]
    U -->|Mixed sound| H["Headset"]
    H -->|Microphone| U
    U -->|Mic enabled| W
    A["Android phone"] -. Optional Bluetooth media .-> U
    L["Linux apps"] --> U
```

Les deux panneaux partagent leurs commandes via SSH. JackTrip transporte le son sur une connexion LAN distincte. Chaque bureau peut demander une connexion pendant que le panneau Windows est actif. Le serveur Ubuntu ne peut pas lancer une application Windows fermée.

### Pourquoi deux câbles virtuels

Un câble virtuel fonctionne comme une patte de raccordement dans Windows. Les applications jouent au son sur une extrémité et une application différente lit l’autre extrémité.

| Chemin | Itinéraire | Motif |
| --- | --- | --- |
| Lecture Windows | Application → **CABLE Input** → **CABLE Output** → JackTrip → Ubuntu | Le client a besoin d’un point de terminaison d’enregistrement pour lire ce qu’une application diffuse. CABLE Output transporte l’audio du bureau. |
| Microphone du casque | Ubuntu → pont de retour → lecture **Line 1** → enregistrement **Line 1** → application Windows | Le deuxième câble conserve le microphone séparé. Choisir CABLE Output comme microphone d’application peut transmettre le son du bureau dans un appel. |

### Outils et alternatives

| Composant utilisé ici | Fonction | Si vous adaptez le projet |
| --- | --- | --- |
| [JackTrip](https://jacktrip.github.io/jacktrip/) et `pipewire-jack` | Audio réseau bidirectionnel. La couche de compatibilité JACK expose les ports du récepteur à PipeWire. | Un autre transport réseau nécessite un nouveau lecteur de paquets, des contrôles de connexion et une affectation des ports. |
| [VB-CABLE](https://vb-audio.com/Cable/) | Fournit le chemin de lecture Windows. | Une capture de bouclage pourrait remplacer ce pilote si vous remplacez également la sélection d’entrée actuelle. |
| [Virtual Audio Cable Lite](https://vac.muzychenko.net/en/download.htm) | Crée le chemin indépendant du microphone Line 1. Le fournisseur limite Lite à un usage privé à domicile sans générer de revenus. | Pour d’autres usages, consultez la version complète du fournisseur ou un deuxième câble virtuel sous licence distincte. Vérifiez les noms des points de terminaison avant la connexion. |
| [NAudio](https://github.com/naudio/NAudio) et WASAPI | Le pont Windows réorganise les paquets et restitue le retour vers Line 1. Cela a été ajouté après avoir constaté des coupures avec le rendu direct. | Un autre moteur de rendu nécessite les mêmes vérifications des points de terminaison et les mêmes tests de coupure. |
| [PipeWire](https://pipewire.org/), [WirePlumber](https://pipewire.pages.freedesktop.org/wireplumber/daemon/configuration/bluetooth.html) et [BlueZ](https://www.bluez.org/) | Graphe audio Linux, politique de routage et connexions Bluetooth. | Essayez un casque USB ou un récepteur de casque USB compatible si les connexions Bluetooth simultanées se coupent. |
| OpenSSH, Python, GTK, Tk et Pillow | Contrôles authentifiés et deux panneaux de bureau. | Conservez un trafic de contrôle séparé de l’audio si vous créez une autre interface. |

Voici les composants utilisés pour cette configuration. Les alternatives sont des suggestions de conception. Le lanceur actuel attend des noms particuliers pour les périphériques virtuels dans `scripts/EnsureClient.ps1` et `scripts/ReturnBridge.cs`. Mettez les deux à jour lors d’un changement de point de terminaison et conservez les deux chemins séparés.

## Utilisation quotidienne

Ouvrez Audio Hub sur les deux bureaux. Chaque panneau peut démarrer ou arrêter la connexion pendant que le panneau Windows est actif. Les panneaux partagent l’état de routage Linux. Aucun processus de connexion n’est nécessaire.

| Contrôle | Action |
| --- | --- |
| Connection | Démarre le récepteur protégé et le client Windows. ON nécessite la poignée de main avec l’homologue, l’activité des paquets LAN et un rapport Windows de retour récent. |
| Playback | Relie le casque et autorise l’audio Windows. OFF le dissocie et remplace le PCM sortant par du silence après synchronisation. La connexion reste ouverte. |
| Microphone | Un clic sur l’un des postes partage le micro avec Windows. Après une activation réussie, il se réactive à la reconnexion vérifiée du même casque. Pour annuler, coupez le micro, changez de casque ou de destination Listen on, ou cliquez sur Saved hors connexion. |
| Headset | Choisissez un casque détecté depuis l’un des deux postes. Auto privilégie la sortie Linux par défaut si elle est compatible. |
| Close window | Sous Windows, cliquez sur l’icône de la zone de notification pour rouvrir le panneau masqué. Un clic droit puis **Exit** déconnecte et quitte. Linux réduit la fenêtre. La lecture continue et le micro activé ici est libéré. |
| Disconnect and exit | Arrête la session audio partagée et ferme ce panneau après les vérifications d’arrêt. L’autre panneau reste disponible. |

**Attendez OFF avant de lire du contenu privé.** Les contrôles interrogent périodiquement l’état. SYNCING signifie que l’émetteur n’a pas encore confirmé la modification de lecture. CHECKING ou LINKED signifie que le chemin n’est pas vérifié. Déconnectez-vous pour arrêter complètement. Un nombre élevé de paquets ne garantit pas à lui seul une parole intelligible.

## Construire votre propre configuration

Commencez avec Ubuntu et un ordinateur Windows sur le même LAN. Faites d’abord fonctionner le casque Linux seul. Installez les deux composants de bureau à partir de la même révision. Conservez les deux fichiers de paramètres locaux hors de Git.

### Prérequis

- Un réseau IPv4 LAN direct de confiance, de préférence Ethernet. Réservez des adresses stables pour l’hôte et chaque interface cliente autorisée. SSH transporte les commandes et les compteurs. JackTrip transporte **de l’audio UDP non chiffré** sur le port 4464. Gardez-le hors des réseaux publics et ne transférez jamais ce port depuis Internet.
- Un bureau Linux avec une session utilisateur systemd, GTK 3, Python 3.10+, Pillow 9.1+ (python3-pil), PyGObject, PipeWire avec JACK et la compatibilité PulseAudio, WirePlumber, JackTrip, un serveur OpenSSH, Bash, util-linux, iproute2, nftables, iptables et sudo. Le garde cible une configuration nftables et iptables similaire à celle utilisée par l’exemple. Vérifiez la compatibilité avant l’installation.
- Windows avec Python 3.10+ incluant Tk, Pillow 9.1+ (`python -m pip install Pillow`), Windows PowerShell 5.1, le client OpenSSH, JackTrip avec prise en charge de RtAudio et une DLL NAudio à assemblage unique compatible avec .NET Framework et de confiance. Les scripts compilent le pont localement. Vérifiez la compatibilité avec l’autotest ci-dessous.
- Deux câbles virtuels indépendants avec les noms de points de terminaison indiqués ci-dessus. L’exemple utilise VB-CABLE et Virtual Audio Cable Lite. Utilisez les paquets officiels dans les conditions de leurs licences respectives. Aucun pilote, binaire ou licence tiers n’est fourni.
- Les deux extrémités utilisent 48 kHz, du PCM16 stéréo et 256 trames par paquet. Le serveur Linux envoie deux copies de paquets pour la récupération. Vérifiez que le réseau transporte ces datagrammes plus volumineux. Le pont de retour attend cette disposition exacte des paquets JackTrip.

### 1. Configurer le serveur Ubuntu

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

### 2. Configurer le client Windows

1. Installez les prérequis et configurez les deux câbles pour la stéréo à 48 kHz. Acheminez les applications Windows souhaitées vers **CABLE Input**. Désactivez la surveillance de l’appareil sur le câble de retour. Gardez les ports locaux 4466 et 4467 libres.
2. Configurez un alias SSH basé sur une clé pour le compte du bureau Linux. Vérifiez indépendamment l’empreinte de l’hôte avant de lui faire confiance. Confirmez que `ssh -o BatchMode=yes hub-host true` fonctionne avec votre alias.
3. Copiez `setup/windows.example.json` vers `scripts/local.json`. Définissez l’alias, le chemin du projet Linux relatif au dossier personnel de l’utilisateur, l’adresse IPv4 du serveur ainsi que les chemins exacts de l’exécutable et de la DLL de confiance. Utilisez `Get-NetIPAddress -AddressFamily IPv4` pour associer les adresses IPv4 locales aux index numériques d’interface dans `sources`. Le client vérifie l’itinéraire direct sélectionné avant de démarrer. Il ne réécrit jamais les routes ni les paramètres VPN.
4. Testez le pont et ouvrez **Audio Hub.cmd**. Conservez le projet dans un dossier privé accessible en écriture uniquement aux utilisateurs de confiance.

```powershell
powershell.exe -NoProfile -File .\scripts\ReturnBridge.ps1 -CheckOnly
```

### 3. Vérifier les deux directions

1. Ouvrez les deux panneaux. Sélectionnez **Auto** ou le casque souhaité, puis activez **Connection**. Attendez **Connected** et consultez **Details** sur les deux ordinateurs.
2. Avec le microphone désactivé, diffusez un son Windows discret. Activez puis désactivez la lecture depuis Ubuntu, puis depuis Windows. Vérifiez que le son suit les deux panneaux.
3. Arrêtez la lecture et sélectionnez **Line 1** comme entrée d’une application Windows. Activez le microphone et consultez le niveau d’entrée de l’application. Désactivez de nouveau le microphone. Évitez d’activer la surveillance de l’appareil Windows.

## Android et iPad

### Android à la maison

Utilisez les paramètres Bluetooth du téléphone. Ce chemin est indépendant du client Windows. Cette version ne contient aucune application mobile Audio Hub ni aucune commande mobile.

1. Connectez le casque à Ubuntu et sélectionnez-le pour la sortie et l’entrée dans les paramètres Son d’Ubuntu. Pour un premier test d’appel, privilégiez un récepteur de casque USB pris en charge.
2. Ouvrez les paramètres Bluetooth d’Ubuntu, puis associez le téléphone à l’ordinateur Ubuntu. Confirmez le code d’association sur les deux appareils.
3. Sur Android, ouvrez les paramètres de l’ordinateur associé sous **Connected devices**. Activez **Media audio** si cette option est proposée. Faites écouter quelque chose discrètement et vérifiez que le flux du téléphone atteint le casque via Linux. Pour les appels, activez **Phone audio** si disponible et choisissez l’ordinateur comme appareil Bluetooth de l’appel. Les noms et options varient. Consultez [l’aide Bluetooth d’Android](https://support.google.com/android/answer/9769184?hl=en).
4. Avec le partage du microphone Windows désactivé, effectuez un bref appel test avec une personne consentante. Vérifiez que les deux interlocuteurs peuvent s’entendre et contrôlez le silence séparément. Ubuntu doit disposer des rôles Bluetooth et du routage audio appropriés. Utilisez `pw-link -l` pour inspecter les liaisons avant d’en ajouter manuellement.

**Ce qui a fonctionné ici.** L’audio Android est apparu dans PipeWire. Un appel bidirectionnel a fonctionné avec le téléphone connecté à Ubuntu par Bluetooth et le casque utilisant son récepteur USB. L’utilisation du Bluetooth pour les deux liaisons a provoqué des échecs audio dans cette même configuration. Le comportement de reconnexion et de désactivation du son nécessite encore des tests. Le commutateur du microphone sur le bureau ne contrôle que le retour vers Windows. Utilisez la commande de silence propre au téléphone pour les appels téléphoniques.

### iPad et Mac

Un iPad peut constituer une source multimédia supplémentaire. Si Ubuntu annonce un récepteur audio Bluetooth compatible, essayez de l’associer depuis [Réglages → Bluetooth sur iPad](https://support.apple.com/en-gb/guide/ipad/ipad997da4cf/ipados). Vérifiez la présence d’un flux entrant sur Ubuntu. Une entrée ligne physique avec un adaptateur audio compatible constitue une autre expérience. L’audio, les appels et les commandes iPad ne sont pas testés. macOS et MacBook ne sont pas testés non plus.

## Feuille de route

**Écouter hors domicile.** Un futur écouteur Android pourrait recevoir un mélange du serveur Ubuntu via les données mobiles ou un autre réseau Wi-Fi. Le casque se connecterait alors directement au téléphone. L’idée est une écoute en direct sans enregistrer d’enregistrement.

- Commencez avec un flux d’écoute uniquement. Laissez le propriétaire choisir les applications domestiques à partager et arrêter la session depuis chaque extrémité.
- Exigez une autorisation explicite de l’appareil, un transport chiffré, une révocation et un indicateur de diffusion évident. Excluez les microphones du mélange par défaut.
- Testez les changements de bande passante mobile, le délai, le transfert Bluetooth, l’autonomie et la reprise automatique après un changement de réseau du téléphone.

Ceci est une proposition. Le client actuel vérifie une route LAN directe. N’exposez pas le port JackTrip actuel sur Internet.

D’autres idées incluent un récepteur iPad, un client macOS et des guides traduits. Consultez [l’invite de traduction](docs/TRANSLATION-PROMPT.md) pour contribuer à la documentation.

## Diagnostic et désinstallation

- L’attente de Windows signifie que le récepteur est prêt pour un client. Vérifiez le panneau Windows, l’alias SSH configuré, les points de terminaison audio et la route LAN directe. Un processus JackTrip sans rapport peut bloquer le démarrage.
- Vérifiez `systemctl --user status audiohub-lan.service` et `journalctl --user -u audiohub-lan.service` pour les erreurs du récepteur. Le service exécute le garde et un récepteur. Le panneau Windows gère un client et un pont PowerShell. Le microphone peut également conserver temporairement un flux en mode appel et deux liens PipeWire.
- Les compteurs Missing et recovered concernent le chemin de retour. Les observations vides comptent les lectures de file à l’arrivée des paquets, et non les mesures de coupures audibles. Les trims limitent le retard excessif dans la file. Conservez le microphone désactivé pour une lecture Bluetooth de haute qualité.
- Si une fenêtre plante, rouvriez-la pour récupérer la session. Si SSH échoue, utilisez le panneau Linux pour vous déconnecter. Pour l’arrêt manuel, utilisez `systemctl --user stop audiohub-lan.service`. Vérifiez qu’un garde n’a pas été conservé après une sortie anormale. Fermez-le uniquement après l’arrêt du récepteur.
- Pour désinstaller, déconnectez-vous, quittez les deux panneaux, supprimez l’unité utilisateur et rechargez le gestionnaire utilisateur. Demandez à l’administrateur de supprimer l’autorisation du programme auxiliaire et le programme installé après confirmation du nettoyage du pare-feu. Supprimez les dossiers du projet lorsqu’ils ne sont plus nécessaires.

## Développement des contrôles

Les deux lanceurs utilisent des widgets natifs GTK et Tk. `scripts/presentation.py` définit les lignes, les icônes, les libellés d’état, les règles de confirmation et le déroulement d’arrêt. `scripts/hub_ui.py` gère le canal de contrôle. Les tests de l’interface utilisent des états synthétiques et ne se connectent jamais aux appareils audio.

```sh
python tests/test_presentation.py
python tests/preview.py preview.png
```

Sous Linux, utilisez `python3` et une session graphique ou `xvfb-run`. Le programme d’aperçu Windows nécessite une version de Pillow prenant en charge la capture d’une fenêtre individuelle. Le panneau de bureau ne capture pas lui-même les fenêtres.

## Retours et contributions

Les suggestions, corrections et rapports de compatibilité matérielle sont les bienvenus. Indiquez votre système d’exploitation, le type de connexion, vos attentes et ce qui s’est passé. Supprimez les détails identifiants des captures d’écran et des journaux. Un petit test reproductible est particulièrement utile.

## Confidentialité et licence

Conservez privés les paramètres propres à la machine, les clés SSH, les journaux et l’état d’exécution. Le projet ignore la configuration locale et les artefacts générés. Examinez les fichiers indexés avant de partager toute modification. Le pont traite l’audio en mémoire. Les applications qui reçoivent Line 1 disposent de leurs propres paramètres d’enregistrement et de confidentialité.

Cette version est **disponible en code source** sous la [Licence gratuite de partage Audio Hub 1.0](LICENSE). Vous pouvez l’utiliser, la modifier et la partager gratuitement. Vous ne pouvez pas la vendre, facturer son accès ou l’inclure dans une offre payante. Si vous distribuez une version ou proposez ses fonctionnalités comme service, publiez gratuitement le code source correspondant sous les mêmes conditions. Les modifications personnelles conservées entièrement privées ne nécessitent aucune publication.

La condition de gratuité ne relève pas de la [Définition de l’Open Source](https://opensource.org/osd). Les copies antérieures distribuées sous MIT conservent leurs conditions originales. Les pilotes et autres outils externes disposent de licences distinctes.

<br><br>
[![Buy me some token](assets/buy-me-some-token.svg)](https://buymeacoffee.com/taster)
