<p align="center">
  <img src="custom_components/tuya_project_cloud/brand/icon@2x.png" alt="Tuya Project Cloud" width="128">
</p>

<h1 align="center">Tuya Project Cloud pour Home Assistant</h1>

<p align="center">
  <a href="https://github.com/sponsors/Ebenhoeh80"><img src="https://img.shields.io/badge/%E2%9D%A4%20Sponsoriser%20sur%20GitHub-EA4AAA?style=for-the-badge&logo=githubsponsors&logoColor=white" alt="Sponsoriser sur GitHub"></a>
  <a href="https://www.paypal.com/pool/9p84qTHCFr?sr=wccr"><img src="https://img.shields.io/badge/%E2%9D%A4%20Faire%20un%20don%20via%20PayPal-00457C.svg?style=for-the-badge&logo=paypal&logoColor=white" alt="Faire un don via PayPal"></a>
  <a href="https://buymeacoffee.com/daneben"><img src="https://img.shields.io/badge/%E2%98%95%20Buy%20me%20a%20coffee-FFDD00.svg?style=for-the-badge&logo=buymeacoffee&logoColor=black" alt="Buy Me a Coffee"></a>
</p>

<p align="center">
  <a href="https://github.com/hacs/default"><img src="https://img.shields.io/badge/HACS-Custom-orange.svg?style=for-the-badge" alt="HACS Custom"></a>
  <a href="https://github.com/Ebenhoeh80/tuya_project_cloud/releases"><img src="https://img.shields.io/github/v/release/Ebenhoeh80/tuya_project_cloud?style=for-the-badge" alt="Version GitHub"></a>
  <a href="https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/validate.yml"><img src="https://img.shields.io/github/actions/workflow/status/Ebenhoeh80/tuya_project_cloud/validate.yml?style=for-the-badge&label=Validation" alt="Validation"></a>
  <a href="https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/tests.yml"><img src="https://img.shields.io/github/actions/workflow/status/Ebenhoeh80/tuya_project_cloud/tests.yml?style=for-the-badge&label=Tests" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/Licence-MIT-green.svg?style=for-the-badge" alt="Licence : MIT"></a>
</p>

<p align="center"><strong><a href="README.md">English</a> · <a href="README.de.md">Deutsch</a> · Français · <a href="README.es.md">Español</a></strong></p>

<p align="center"><strong>Pilotez vos appareils Tuya via votre propre projet cloud – uniquement avec un Access ID et un Access Secret.</strong></p>

<p align="center">Pas de connexion à l'application · Pas de jeton utilisateur à l'exécution · Pas de connexion par QR code dans Home Assistant · <strong>interrogation cloud uniquement</strong></p>

---

Cette intégration est volontairement légère : elle interroge l'API OpenAPI officielle de Tuya, crée des entités à partir des points de données (DPS) que les appareils remontent réellement, et ajoute les valeurs shadow IoT Core ainsi que les caméras. Elle n'est **pas un remplacement** de l'intégration officielle Tuya, mais une alternative spécialisée lorsque l'authentification doit se faire uniquement via un projet cloud.

## ✨ Points forts

| | | |
| --- | --- | --- |
| ☁️ **Projet cloud propre** — Access ID et Access Secret, sans compte d'application à l'exécution | 🚫 **Authentification cloud uniquement** — ni connexion par QR code ni jeton utilisateur dans Home Assistant | 🧩 **Entités dynamiques** — les appareils et points de données créent des interrupteurs, capteurs, nombres, lumières, climatisations et volets |
| 🔋 **Shadow IoT Core** — valeurs supplémentaires de wallbox et d'appareils via l'API thing-shadow | 📹 **Prise en charge des caméras** — RTSP lorsque c'est possible, avec un proxy HLS local pour les caméras à batterie | 🌍 **Localisation complète** — textes d'interface, documentation et notes de version en anglais et en allemand |


## Sommaire

- [Pour qui](#-pour-qui)
- [Comparaison avec les autres intégrations Tuya](#-comparaison-avec-les-autres-intégrations-tuya)
- [Prérequis](#-prérequis)
- [Tuya Developer Platform : créer le projet et lier le compte d'application](#️-tuya-developer-platform--créer-le-projet-et-lier-le-compte-dapplication)
- [Installation](#️-installation)
- [Configuration dans Home Assistant](#️-configuration-dans-home-assistant)
- [Entités et services](#-entités-et-services)
- [Sécurité et confidentialité](#-sécurité-et-confidentialité)
- [Dépannage](#-dépannage)
- [Limites connues](#️-limites-connues)
- [Développement et contribution](#‍-développement-et-contribution)
- [Statut du projet et inscription au catalogue](#️-statut-du-projet-et-inscription-au-catalogue)
- [Licence](#-licence)

## ✨ Pour qui

Vous souhaitez …

- … utiliser vos appareils Tuya avec les identifiants de votre **propre projet cloud**, sans vous connecter avec un compte d'application à l'exécution.
- … voir des valeurs supplémentaires que l'intégration officielle n'affiche pas – par exemple les données IoT Core shadow d'une wallbox.
- … régler le courant de charge d'une wallbox compatible via un seul point de données, strictement limité (`x_charge_current`, confirmé par relecture).
- … faire fonctionner une caméra via un proxy HLS local qui renouvelle de façon transparente les URL Tuya signées qui expirent.
- … disposer d'une interface complète en allemand **et** en anglais, d'une documentation entretenue et d'ID d'entités stables – les nouvelles entités sont toujours ajoutées.

Si vous avez surtout besoin d'une large couverture d'appareils avec une configuration minimale, l'[intégration officielle Tuya](https://www.home-assistant.io/integrations/tuya/) est généralement le meilleur choix. Si ce sont avant tout les valeurs DPS manquantes et les entités du tableau de bord énergie qui comptent, jetez un œil à [Xtend Tuya](https://github.com/azerty9971/xtend_tuya).

## 🔀 Comparaison avec les autres intégrations Tuya

| Critère | Intégration officielle Tuya | Xtend Tuya | Tuya Project Cloud |
| --- | --- | --- | --- |
| Connexion dans Home Assistant | Code utilisateur depuis l'application, QR code scanné dans l'application | Facultatif sans identifiants cloud **en plus** de l'intégration officielle ; identifiants cloud possibles pour une couverture complète | Uniquement Access ID + Access Secret de votre propre projet cloud |
| Compte d'application requis à l'exécution | Oui (code utilisateur/QR) | Non si des identifiants cloud sont utilisés ; sinon compte d'application | **Non.** Le compte d'application est lié une seule fois dans la console Tuya |
| Source de données | SDK Tuya, push cloud, catégories d'appareils prises en charge | Ajoute les entités de l'intégration officielle et lit des DP supplémentaires ; selon le [README du projet](https://github.com/azerty9971/xtend_tuya), utilise en partie des « hacks » | API Tuya OpenAPI, interrogation cloud (10–900 s), plus shadow IoT Core |
| Couverture d'appareils | Large, mais limitée aux catégories du SDK | Très large, y compris les DP « cachés » | Dynamique à partir de `status`/`functions` et des propriétés shadow disponibles ; les codes inconnus ne sont jamais inventés |
| Capteurs supplémentaires | Uniquement les champs remontés par le SDK | Nombreux, parfois avec correction automatique | Capteurs shadow selon la présence (puissance par phase, températures, dernière charge), quatre codes de mesure vérifiés avec `scale` |
| Thing shadow IoT Core | Ne fait pas partie de l'intégration | Oui | Oui, avec pilotage du courant de charge confirmé par relecture ; toutes les autres valeurs de configuration restent en lecture seule |
| Vue en direct | Pas de proxy dédié pour les URL qui expirent | Chemin WebRTC/HLS propre, nécessitant parfois des jetons liés à l'utilisateur | RTSP pour les caméras alimentées sur secteur, proxy HLS local pour les caméras à batterie ; WebRTC expérimental (sur option) |
| Contrôle local / `local_key` | Non | Non dans le chemin par défaut | **Non.** Cloud uniquement, pas de LAN ni de `local_key` |
| Interface allemande et anglaise | Oui | Majoritairement anglais | Complète DE/EN, y compris aides de formulaire, icônes, textes d'erreur et documentation |
| Licence | Apache-2.0 (Home Assistant Core) | GPL-3.0 | MIT |
| Fonctionnement en parallèle | – | Peut tourner à côté de l'intégration officielle | Oui ; l'identifiant commun `tuya` relie les appareils à partir de HA 2026.8 |

**Important :** Les trois intégrations ont des objectifs différents. Ce projet s'adresse aux utilisateurs disposant de leur propre projet cloud Tuya et souhaitant des entités interopérables et stables. Si vous voulez avant tout « tous les points de données », Xtend Tuya convient mieux ; si vous voulez la configuration standard la plus simple, utilisez l'intégration officielle. Une correspondance technique détaillée des fonctions de Xtend se trouve dans la [matrice de fonctionnalités Xtend](docs/xtend-feature-matrix.md).

## 📋 Prérequis

- Home Assistant **2026.8.0** ou version ultérieure. À partir de cette version, les appareils partageant un identifiant `tuya` sont fiablement affichés comme liés ; `OptionsFlowWithReload` est disponible depuis 2025.8. Sur les anciennes installations, la version 0.4.35 reste utilisable.
- Un compte sur la [Tuya Developer Platform](https://platform.tuya.com/) et un compte d'application Smart Life ou Tuya comportant au moins un appareil.
- Un projet cloud avec une clé d'autorisation (Access ID et Access Secret) et des services API autorisés.
- HACS ou le Marketplace de Home Assistant (les deux listent l'intégration une fois qu'elle figure dans le catalogue).

## 🛠️ Tuya Developer Platform : créer le projet et lier le compte d'application

Les étapes suivantes se déroulent **une seule fois dans la console Tuya**. Dans Home Assistant, vous ne saisirez ensuite que les identifiants et la région.

### 1. Créer un projet cloud

1. Connectez-vous sur [platform.tuya.com](https://platform.tuya.com/).
2. Dans le menu de gauche, ouvrez **Cloud → Development** et choisissez **Create Cloud Project**.
3. Saisissez un nom de projet, sélectionnez **Smart Home** comme **Development Method** et choisissez le **Data Center** correspondant à votre compte d'application.
4. Dans l'assistant de configuration, autorisez les services API proposés. Pour les projets Smart Home, il s'agit généralement de *Smart Home Device Management* (ou *Smart Home Basic Service*), *IoT Core* et *Device Status Notification*. Les noms des menus varient selon le type de projet et la version de la console.
5. Ouvrez le projet. La page **Overview** affiche l'**Access ID** (aussi appelé *Client ID*) et l'**Access Secret** (*Client Secret*) sous **Authorization Key**. Conservez-les en lieu sûr ; ce guide n'affiche jamais le secret.

**Déterminer la région :** Dans l'application, consultez **Me → Settings → Account and Security → Region**. Le data center du projet doit correspondre à cette région, sinon les appareils restent invisibles. Correspondance : China → `cn`, Western America → `us`, Eastern America → `us_east`, Central Europe → `eu`, Western Europe → `eu_west`, India → `in`, Singapore → `sg`.

### 2. Lier le compte d'application au projet

1. Ouvrez l'onglet **Devices** du projet.
2. Choisissez **Link Tuya App Account → Add App Account**. Un QR code apparaît.
3. Scannez le QR code avec l'**application Smart Life ou Tuya** et confirmez la connexion dans l'application (*Confirm login*).
4. Dans la console, choisissez la méthode de liaison des appareils : pour un démarrage rapide, sélectionnez **Automatic Link** avec les autorisations **Read, Write, Manage**. Validez avec **OK**.
5. Vérifiez sous **All Devices** que vos appareils figurent dans la liste. Seuls les appareils visibles ici sont accessibles via l'OpenAPI.

Un compte d'application peut être lié à deux projets au maximum. Pour un troisième projet, il faut d'abord le délier d'un autre projet. Après l'ajout de nouveaux appareils dans l'application, vérifiez la liste d'appareils du projet et renouvelez la liaison si nécessaire.

> **Différence avec l'intégration officielle :** Sa configuration demande un **User Code** (application : **Me → ⚙ → Account and Security → User Code**) et fait scanner par l'application un QR code affiché par Home Assistant. Cette intégration n'utilise **délibérément aucun** User Code ni mot de passe d'application. La liaison unique du compte d'application dans la console Tuya reste néanmoins nécessaire, car sans elle les appareils restent invisibles pour tout projet cloud.

### 3. Autoriser les services API

1. Ouvrez l'onglet **Service API** du projet et choisissez **Go to Authorize**. Autre possibilité : ouvrez **Cloud → Cloud Services**, recherchez le service, souscrivez (essai gratuit si disponible) et affectez-le au projet.
2. Autorisez les services dont vous avez besoin :
   - **Smart Home Device Management** (ou *Smart Home Basic Service*) : liste des appareils, statut et commandes. Sans cela, Tuya répond avec `28841105`.
   - **IoT Core** : données thing shadow, par exemple les valeurs de la wallbox. Sans cela, l'API shadow refuse l'accès.
   - **IoT Video Live Stream** (appelé aussi *IoT Live Video Stream* dans la référence API) : allocation de flux pour les caméras.
3. Validez avec **OK**. Les modifications des services API prennent effet dans Home Assistant après le rechargement de l'entrée d'intégration.

Les API d'appareils, de statut et shadow n'utilisent volontairement pas `iot-03` (non autorisé : `28841105`). Le chemin WebRTC optionnel utilise `/v1.0/iot-03/open-hub/access-config` uniquement pour la configuration MQTT ; il est désactivé par défaut.

## ⬇️ Installation

### Marketplace / HACS

1. Dans Home Assistant, ouvrez le **Marketplace** (à partir de 2026.11) ou **HACS → Intégrations**.
2. Recherchez **Tuya Project Cloud** et installez-le. Pas encore listé ? Dans HACS, choisissez **Add custom repository**, URL `https://github.com/Ebenhoeh80/tuya_project_cloud`, catégorie **Integration**.
3. Redémarrez Home Assistant.
4. Allez dans **Paramètres → Appareils et services → Ajouter une intégration → Tuya Project Cloud**.

### Manuel

Copiez le dossier `custom_components/tuya_project_cloud` dans `/config/custom_components/` et redémarrez Home Assistant. Ajoutez ensuite l'entrée d'intégration comme décrit ci-dessus.

## ⚙️ Configuration dans Home Assistant

| Champ | Signification |
| --- | --- |
| Access ID | Access ID / client ID issu de **Overview → Authorization Key** du projet Tuya |
| Access Secret | Le secret correspondant ; saisi masqué dans le formulaire |
| Région | Data center du projet : `cn`, `us`, `us_east`, `eu`, `eu_west`, `in`, `sg` |

Les valeurs collées sont nettoyées ; les valeurs vides ou contenant des espaces sont rejetées avant l'appel cloud (`credentials_format`). Si le secret a été renouvelé, utilisez le flux de réauthentification de Home Assistant : **Appareils et services → Tuya Project Cloud → Reauthenticate**.

| Option | Valeur par défaut | Effet |
| --- | --- | --- |
| Intervalle d'interrogation | 30 s | Intervalle de polling cloud, 10–900 s. Les valeurs shadow sont actualisées environ une fois par minute |
| Lire le shadow IoT Core | activé | Crée les capteurs supplémentaires de la wallbox |
| Plateforme caméra | activé | Crée les entités caméra |
| WebRTC (expérimental) | désactivé | Annonce des hooks WebRTC natifs ; Tuya ne répond actuellement pas de manière fiable, HLS reste le chemin principal |
| Contrôle du courant de charge | activé | Autorise l'écriture de `x_charge_current` via l'entité number |
| Utiliser les catégories d'entités | désactivé | Déplace les entités de configuration/diagnostic dans les sections correspondantes |
| Normaliser les unités | désactivé | Applique les unités Tuya connues et les device classes |

Les deux options à activer explicitement (`use_entity_categories`, `normalize_units`) sont désactivées par défaut afin que les tableaux de bord et historiques existants ne soient pas modifiés silencieusement. L'enregistrement des options recharge l'entrée.

## 🧩 Entités et services

L'intégration crée des entités dynamiquement à partir des points de données des appareils. Le tableau présente les principales règles de détection, pas chaque combinaison. De nouvelles entités sont ajoutées ; les entity IDs et unique IDs existants restent inchangés.

| Plateforme | Détection |
| --- | --- |
| Switch | Functions avec `switch`, `onoff`, `power`, `enable` ; les codes Boolean et Enum/Integer/String existants sont conservés, les codes light et fan sont exclus |
| Binary sensor | Uniquement les spécifications d'état Boolean en lecture ; les switches et capteurs existants sont exclus. Plus un capteur de diagnostic `Connectivity` par appareil, qui suit l'indicateur en ligne du cloud |
| Sensor | Codes d'état en lecture seule comme `battery`, `temperature`, `humidity` ; quatre codes de mesure vérifiés (`cur_power`, `cur_voltage`, `cur_current`, `add_ele`) avec `scale` issu des spécifications et unités fixes |
| Number | Functions Integer avec `min`/`max`/`step` ; plus la consigne de courant de charge de la wallbox |
| Select | Functions Enum avec au moins deux options (mode d'enregistrement, comportement à la mise sous tension) ; les options viennent toujours de l'appareil |
| Light | `switch_led` / `led_switch`, `bright_value` optionnel ; les plages Integer valides normalisent la luminosité et les valeurs d'écriture |
| Fan | Catégorie `fs`/`fsd`/`fskg`/`ks` ou codes explicites `fan_switch`, `fan_speed`, `fan_mode`, `windspeed` ; plages et modes issus des spécifications |
| Climate | Catégorie `kt`/`ykq`/`hvac` ou `temp_set` ; modes HVAC/ventilateur/préréglage uniquement issus de vraies spécifications Enum |
| Cover | Catégorie `cl`/`curtain`/`jc` ou `control`/`position` |
| Sensor (shadow) | Propriétés IoT Core `x_*` disponibles : état de fonctionnement, tensions, courants, puissance, énergie, courant de charge, firmware, valeurs par phase, températures, dernière charge |
| Caméra | Catégories `sp`, `sp_wnq`, `jtmspro`, `videolock`, `jtmsbh` ou codes d'état / functions typiques IPC contenant `stream` |

**Wallbox :** Le courant de charge est réglable via une entité number avec les paliers signalés par l'appareil (par exemple 6/8/10/13/16 A). Seul `x_charge_current` est écrit, jamais au-delà du maximum de l'installation. Le readback confirme la modification de propriété signalée, et non l'effet physique pendant une charge active ; cet effet n'est pas vérifié. `x_do_charge`, `x_max_current_cfg`, les réglages de mise à la terre, NFC et plug-and-charge ne sont **jamais** écrits. Il existe aussi une cible et un interrupteur « Contrôle de charge moyenné » (désactivé par défaut) qui alterne entre paliers voisins lorsqu'une cible ne peut pas être atteinte exactement. Le chemin de code n'est actif que pendant la charge ; « non vérifié » désigne l'absence de vérification physique par rapport au courant de phase mesuré, et non l'absence de chemin de code. Ce n'est pas un contrôleur de surplus solaire.

**Caméra :** Les caméras alimentées sur secteur utilisent directement RTSP avec un renouvellement proactif avant l'expiration de l'URL. Les caméras à batterie passent par le proxy inverse HLS local avec une playlist stable. Historiquement, l'œilleton de porte a présenté à la fois une vidéo visible après normalisation MIME et, plus tard, à nouveau des problèmes de spinner de chargement ; la cause n'est pas définitivement élucidée. Le proxy renouvelle automatiquement la source Tuya ; redémarrer le flux aide en cas de spinner. L'application Smart Life ne propose pas de commutateur ONVIF ou RTSP.

**Service :** `tuya_project_cloud.get_device_status` renvoie des données de statut mises en cache et expurgées, et optionnellement des valeurs shadow. Il n'envoie aucune commande. Les paramètres sont `device_id` et `include_shadow` ; la réponse contient `name`, `online`, `status` et, avec `include_shadow`, un objet `shadow` supplémentaire.

## 🔒 Sécurité et confidentialité

- Lors de l'exécution, seuls l'Access ID et l'Access Secret du projet sont utilisés – ni mot de passe d'application, ni User Code, ni jeton utilisateur.
- Les identifiants sont stockés dans l'entrée de configuration de Home Assistant et n'y sont pas chiffrés davantage. Le secret est masqué dans le formulaire.
- Les diagnostics et le service de statut suppriment les jetons, secrets, `local_key`, UID, données de localisation, URL de flux et `m3u8` ; les ID d'appareils sont pseudonymisés.
- Les URL de proxy locales contiennent un jeton opaque de 144 bits. Il agit comme une clé d'accès au flux en direct et ne doit pas être partagé.
- Le proxy ne récupère que des hôtes http(s) publics, vérifie les redirections, limite la taille des réponses et définit des en-têtes de sécurité. Les noms DNS résolus ne sont pas revérifiés.
- Le contrôle de la wallbox est une fonction physique : utilisez des automatisations à faible taux d'écriture et vérifiez-les lors d'une vraie charge.

Détails : [SECURITY.md](SECURITY.md).

## 🩺 Dépannage

| Symptôme | Cause probable | Solution |
| --- | --- | --- |
| Aucun appareil après la configuration | Compte d'application non lié ou mauvaise région | Vérifiez **Devices → Link Tuya App Account** dans la console Tuya ; comparez la région avec celle de l'application |
| Erreur `28841105` | Service API non autorisé | Vérifiez **Service API → Go to Authorize** ou **Cloud → Cloud Services** |
| `invalid_auth` | Secret incorrect, renouvelé ou contenant des espaces | Réauthentifiez ; copiez les valeurs depuis la console et supprimez les espaces |
| `cannot_connect` | Mauvaise région ou absence de connectivité réseau | Corrigez la région et vérifiez l'accessibilité de l'OpenAPI |
| Log : `exceeds 20 pages` | Tuya signale plus d'environ 2 000 appareils ; ceux au-delà ne sont pas lus | Restreignez le périmètre du projet ; l'avertissement ne contient aucun ID |
| La wallbox affiche `2003` / `2009` | L'appareil ne propose pas les anciens endpoints `/status` et `/functions` | Attendu pour les appareils IoT Core ; les capteurs shadow fonctionnent malgré tout |
| La caméra n'affiche qu'un spinner | Problème de source Tuya, MIME ou playlist ; historiquement incohérent | Redémarrez le flux ; le proxy renouvelle la source. Pas de commutateur ONVIF/RTSP dans l'application |
| Le flux se termine avec `404` | URL Tuya signée expirée | Le proxy alloue une nouvelle source ; redémarrez le flux si nécessaire |
| Erreur WebRTC au démarrage de HA | Chemin expérimental sans réponse de l'appareil | Connu et sans gravité ; `enable_webrtc` est désactivé par défaut. Si activé, désactivez-le et utilisez HLS |
| Caméra sur batterie : image noire alors que l'application affiche une image | La source HLS cloud de certains modèles sur batterie renvoie des images noires ; l'application du fabricant utilise un canal peer-to-peer hors de l'API cloud | Non corrigeable dans l'intégration. Vérifiez les mises à jour de firmware et signalez le cas dans [#20](https://github.com/Ebenhoeh80/tuya_project_cloud/issues/20) |

## ⚠️ Limites connues

- Interrogation cloud uniquement ; pas de LAN, pas de `local_key`, pas de push Pulsar et pas de découverte d'appareils via MQTT.
- Les API d'appareils, de statut et shadow n'utilisent pas `iot-03` (non autorisé : `28841105`) ; seul le chemin WebRTC optionnel en récupère sa configuration MQTT.
- Les limites de débit Tuya s'appliquent par projet ; les commandes sont d'environ 4 par seconde.
- La mise à l'échelle des valeurs shadow `x_*` provient de références communautaires et n'est pas confirmée par le fabricant. Les heures ambiguës et les compteurs bruts sont omis.
- WebRTC est expérimental et désactivé par défaut ; le proxy HLS reste le chemin principal effectif.
- Un protocole de test PTZ complet et l'effet du contrôle de charge moyenné pendant une charge active ne sont pas vérifiés.
- Certains modèles de caméras sur batterie renvoient des images noires depuis la source HLS cloud de Tuya, alors que l'application du fabricant affiche une image via un canal peer-to-peer que l'API cloud n'expose pas. La lecture HLS dans Home Assistant reste noire pour ces modèles ; le fabricant a été interrogé sur le firmware et les conditions de licence. Les signalements sont collectés dans [#20](https://github.com/Ebenhoeh80/tuya_project_cloud/issues/20).

## 🧑‍💻 Développement et contribution

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements_test.txt
.venv\Scripts\python -m pytest -q
.venv\Scripts\python -m ruff check custom_components tests
.venv\Scripts\python -m ruff format --check custom_components tests
```

Contexte et décisions : [architecture](docs/architektur.md), [faisabilité](docs/machbarkeit.md), [plan de test API](docs/api-testplan.md), [matrice de fonctionnalités Xtend](docs/xtend-feature-matrix.md). Les versions allemandes sont liées depuis le [README allemand](README.de.md).

Veuillez signaler les bugs et les demandes de fonctionnalités via les [GitHub Issues](https://github.com/Ebenhoeh80/tuya_project_cloud/issues). Ne publiez pas d'identifiants, de jetons, d'URL de flux ni d'ID bruts d'appareils dans les logs ou les captures d'écran. Les modifications de la documentation sont toujours faites en allemand **et** en anglais.

## 🗂️ Statut du projet et inscription au catalogue

La version actuelle figure dans le [CHANGELOG.md](CHANGELOG.md). Les conditions techniques d'inscription dans le catalogue HACS/Marketplace sont remplies :

- un dépôt, une intégration sous `custom_components/tuya_project_cloud/` ;
- `hacs.json` et `manifest.json` avec `domain`, `name`, `version`, `documentation`, `issue_tracker`, `codeowners` et `categories` ;
- `translations/en.json` et `translations/de.json` complets ainsi que `icons.json` ;
- ressources de marque sous `custom_components/tuya_project_cloud/brand/`, licence MIT, description du dépôt, topics et issues activées ;
- GitHub Actions pour **Hassfest** et la **HACS Action** à chaque push et pull request ;
- releases GitHub complètes avec un asset ZIP (`tuya_project_cloud.zip`) et des notes de version DE/EN ; le tag et la version du manifest concordent.

L'inscription elle-même se fait par une pull request vers la liste `integration` de `hacs/default` (ordre alphabétique), déposée par le propriétaire du dépôt, avec des liens vers les exécutions de validation réussies et la dernière release. Jusque-là, l'intégration peut être installée comme dépôt personnalisé.

## 📄 Licence

MIT – voir [LICENSE](LICENSE).

[badge-hacs]: https://img.shields.io/badge/HACS-Custom-orange.svg
[hacs-action]: https://hacs.xyz/docs/publish/integration/
[badge-release]: https://img.shields.io/github/v/release/Ebenhoeh80/tuya_project_cloud
[releases]: https://github.com/Ebenhoeh80/tuya_project_cloud/releases
[badge-validate]: https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/validate.yml/badge.svg
[workflow-validate]: https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/validate.yml
[badge-tests]: https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/tests.yml/badge.svg
[workflow-tests]: https://github.com/Ebenhoeh80/tuya_project_cloud/actions/workflows/tests.yml

---

## ❤️ Soutenir ce projet

<div align="center">

**Je développe et maintiens cette intégration pendant mon temps libre et je couvre moi-même les frais de développement.**

Si elle vous fait gagner du temps ou facilite votre installation, une petite contribution volontaire permet de faire avancer le projet. Chaque contribution est appréciée.

<a href="https://github.com/sponsors/Ebenhoeh80"><img src="https://img.shields.io/badge/%E2%9D%A4%20Sponsoriser%20sur%20GitHub-EA4AAA?style=for-the-badge&logo=githubsponsors&logoColor=white" alt="Sponsoriser sur GitHub" height="42"></a>
<a href="https://www.paypal.com/pool/9p84qTHCFr?sr=wccr"><img src="https://img.shields.io/badge/%E2%9D%A4%20Faire%20un%20don%20via%20PayPal-00457C?style=for-the-badge&logo=paypal&logoColor=white" alt="Faire un don via PayPal" height="42"></a>
<a href="https://buymeacoffee.com/daneben"><img src="https://img.shields.io/badge/%E2%98%95%20Buy%20me%20a%20coffee-FFDD00?style=for-the-badge&logo=buymeacoffee&logoColor=black" alt="Buy Me a Coffee" height="42"></a>

</div>
