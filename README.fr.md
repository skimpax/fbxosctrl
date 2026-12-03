# fbxosctrl

🇬🇧 [English](README.md) | 🇫🇷 **Français**

Utilitaire en ligne de commande et bibliothèque Python permettant de surveiller et de contrôler un serveur **Freebox OS** (Freebox Révolution, Pop, Delta, Ultra) via son API REST locale.

> **Note :** Ce dépôt est un fork de [skimpax/fbxosctrl](https://github.com/skimpax/fbxosctrl), créé à l'origine par **skimpax**.

[![GitHub Release](https://shields.io/github/v/release/afer92/fbxosctrl?style=flat-square&logo=github)](https://github.com/afer92/fbxosctrl/releases)
[![Lint & Tests (flake8 + pytest)](https://github.com/afer92/fbxosctrl/actions/workflows/lint.yml/badge.svg)](https://github.com/afer92/fbxosctrl/actions/workflows/lint.yml)
[![Python 3.8+](https://shields.io/badge/python-3.8+-blue.svg?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![License: GPL](https://shields.io/badge/License-GPL-green.svg?style=flat-square)](https://gnu.org)

---

## Fonctionnalités

- **Surveillance système et réseau** : Métriques en temps réel des informations matérielles, températures, temps de fonctionnement (`--sinfo`), statut Ethernet (`--einfo`) et liens xDSL/FTTH (`--linfo`).
- **Gestion du Wi-Fi** : État et contrôle des radios Wi-Fi (`--wrstatus`, `--wron`, `--wroff`) ainsi que de la planification horaire (`--wpstatus`, `--wpon`, `--wpoff`).
- **Réseau et contrôle d'accès** : Suivi des baux DHCP (`--dhcpleases`, `--dhcpstleases`), gestion ciblée ou en masse des redirections de ports (`--pfwd`, `--enable-pfwd`, `--disable-pfwd`, `--delete-pfwd`, `--load-yaml`) et restauration depuis une sauvegarde locale.
- **Communications et répertoire** : Consultation du journal d'appels (`--clist`, `--cnew`), marquage des appels comme lus (`--cread`) et accès aux contacts (`--contacts`).
- **Stockage et téléchargements** : Surveillance des disques connectés (`--dlist`, `--dspace`) et suivi des tâches de téléchargement (`--tlist`).
- **Export flexible et archivage hors ligne** : Sortie terminal, JSON (`-j`), CSV (`--csv`), export YAML des redirections de ports (`--yaml`) et sauvegarde/restauration dans une base SQLite locale (`--save`, `--archive`, `--restore`).

---

## Installation

1. **Cloner le dépôt :**
   ```bash
   git clone https://github.com/afer92/fbxosctrl.git
   cd fbxosctrl
   ```

2. **Créer un environnement virtuel et installer les dépendances :**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

### Script wrapper simplifié (`fbxosctrl.sh`)

Pour éviter de saisir `python3 fbxosctrl.py -c ~/.fbxosctrl` et d'activer manuellement l'environnement virtuel à chaque exécution, vous pouvez utiliser le script `fbxosctrl.sh` inclus :

```bash
# 1. Rendre le script exécutable
chmod +x fbxosctrl.sh

# 2. (Optionnel) Créer un lien symbolique global dans votre PATH
sudo ln -sf "\$(pwd)/fbxosctrl.sh" /usr/local/bin/fbxosctrl

# 3. Exécuter les commandes directement depuis n'importe où
fbxosctrl --sinfo
fbxosctrl --ip                  # Raccourci pour --dhcpleases (liste compacte des IP/baux)
fbxosctrl --pfwd --yaml > port_forwardings.yaml
fbxosctrl --dhcpleases --csv > dhcp_leases.csv
```

> **Astuce :** Le wrapper utilise automatiquement `.venv/bin/python` (s'il est présent), définit `~/.fbxosctrl` comme répertoire de configuration par défaut et propose le raccourci `--ip` pour afficher rapidement la liste des baux DHCP connectés/déconnectés (également compatible avec `--archive`). Vous pouvez surcharger le chemin de configuration à tout moment avec `-c /autre/chemin` ou via la variable d'environnement `FBXOSCTRL_CONF`.

---

## Configuration initiale et enregistrement

Avant d'exécuter des commandes, enregistrez l'application une première fois auprès de votre Freebox Server :

```bash
mkdir -p ~/.fbxosctrl
python3 fbxosctrl.py -c ~/.fbxosctrl --regapp
```

1. Validez la demande d'autorisation directement sur l'**écran LCD/tactile de votre Freebox Server**.
2. Appuyez sur `Entrée` dans votre terminal pour finaliser l'enregistrement.
3. *(Optionnel)* Dans l'interface web Freebox OS (`http://freebox.fr` → *Paramètres de la Freebox* → *Gestion des accès* → *Applications*), accordez des permissions supplémentaires à **Skimpax FbxOSCtrl** si vous souhaitez modifier des paramètres (Wi-Fi, redirections de ports, statut de lecture des appels).

---

## Exemples d'utilisation

### Surveillance et statut
```bash
# Informations système et températures
python3 fbxosctrl.py -c ~/.fbxosctrl --sinfo

# État de la connexion Internet (FTTH / xDSL)
python3 fbxosctrl.py -c ~/.fbxosctrl --linfo

# État de la radio Wi-Fi
python3 fbxosctrl.py -c ~/.fbxosctrl --wrstatus
```

### Export de données (`--csv`, `--yaml` et `-j`)
```bash
# Exporter les baux DHCP actifs en CSV
python3 fbxosctrl.py -c ~/.fbxosctrl --dhcpleases --csv > dhcp_leases.csv

# Exporter les baux DHCP statiques en CSV
python3 fbxosctrl.py -c ~/.fbxosctrl --dhcpstleases --csv > static_leases.csv

# Exporter les redirections de ports en CSV ou en YAML
python3 fbxosctrl.py -c ~/.fbxosctrl --pfwd --csv > port_forwardings.csv
python3 fbxosctrl.py -c ~/.fbxosctrl --pfwd --yaml > port_forwardings.yaml

# Exporter les contacts ou le journal d'appels en CSV
python3 fbxosctrl.py -c ~/.fbxosctrl --contacts --csv > contacts.csv
python3 fbxosctrl.py -c ~/.fbxosctrl --clist --csv > calls.csv

# Afficher la sortie brute au format JSON
python3 fbxosctrl.py -c ~/.fbxosctrl --dhcpleases -j
```

### Archivage local SQLite et mode hors ligne
```bash
# Sauvegarder les baux DHCP actuels dans la base SQLite locale (fbxosctrl.db)
python3 fbxosctrl.py -c ~/.fbxosctrl --dhcpleases --save

# Interroger l'archive locale 100 % hors ligne et exporter en CSV
python3 fbxosctrl.py -c ~/.fbxosctrl --dhcpleases --archive --csv > archived_leases.csv
```

### Gestion des redirections de ports (`--load-yaml`, `--enable-pfwd`, `--disable-pfwd`, `--delete-pfwd`)

Vous pouvez gérer des redirections de ports individuelles par leur **identifiant numérique (ID)** ou leur **commentaire exact**, ou appliquer des actions en masse :

```bash
# Lister les redirections de ports (affiche les IDs et les commentaires)
python3 fbxosctrl.py -c ~/.fbxosctrl --pfwd

# Activer, désactiver ou supprimer une ou plusieurs redirections par ID ou commentaire
python3 fbxosctrl.py -c ~/.fbxosctrl --disable-pfwd 3
python3 fbxosctrl.py -c ~/.fbxosctrl --enable-pfwd "Web Server (HTTPS)"
python3 fbxosctrl.py -c ~/.fbxosctrl --delete-pfwd 3 "Old Test Rule"

# Actions en masse sur toutes les redirections existantes
python3 fbxosctrl.py -c ~/.fbxosctrl --enable-all-pfwds
python3 fbxosctrl.py -c ~/.fbxosctrl --disable-all-pfwds
python3 fbxosctrl.py -c ~/.fbxosctrl --delete-all-pfwds

# Remplacer toutes les redirections par celles définies dans example_ports.yaml
python3 fbxosctrl.py -c ~/.fbxosctrl --load-yaml example_ports.yaml
```

> **Attention :** L'exécution de `--load-yaml` **supprime toutes les redirections de ports existantes** sur votre Freebox avant d'appliquer les règles du fichier YAML.

#### Structure du fichier YAML (`example_ports.yaml`)

Champs obligatoires par entrée : `comment`, `wan_port_start` et `lan_ip`. Tous les autres champs sont facultatifs.

```yaml
ports:
  - comment: "Web Server (HTTPS)"
    enabled: true          # Optionnel (défaut : true)
    ip_proto: "tcp"        # Optionnel : "tcp" ou "udp" (défaut : "tcp")
    wan_port_start: 443    # Obligatoire
    wan_port_end: 443      # Optionnel (défaut : identique à wan_port_start)
    lan_ip: "192.168.1.10" # Obligatoire
    lan_port: 443          # Optionnel (défaut : 22)
    src_ip: "0.0.0.0"      # Optionnel (défaut : "0.0.0.0")
```

---

## Options en ligne de commande

### Général et configuration

| Option | Description |
| :--- | :--- |
| `-h`, `--help` | Afficher l'aide et quitter |
| `--version` | Afficher le numéro de version et quitter |
| `-v` | Activer le mode verbeux |
| `-c CONF_PATH` | Spécifier le répertoire de configuration (ex. `~/.fbxosctrl`) |
| `--regapp` | Enregistrer l'application auprès du Freebox Server |

### Surveillance système et connexion

| Option | Description |
| :--- | :--- |
| `--sinfo` | Afficher les informations système, températures et temps de fonctionnement |
| `--einfo` | Afficher l'état des ports Ethernet |
| `--linfo` | Afficher les métriques de connexion xDSL / FTTH |
| `--reboot` | Redémarrer le Freebox Server |

### Contrôle du Wi-Fi

| Option | Description |
| :--- | :--- |
| `--wrstatus` | Vérifier l'état actuel de la radio Wi-Fi |
| `--wron` | Activer la radio Wi-Fi |
| `--wroff` | Désactiver la radio Wi-Fi |
| `--wpstatus` | Vérifier l'état de la planification Wi-Fi |
| `--wpon` | Activer la planification Wi-Fi |
| `--wpoff` | Désactiver la planification Wi-Fi |

### DHCP et redirections de ports

| Option | Description |
| :--- | :--- |
| `--dhcpleases` | Lister les baux DHCP actifs |
| `--dhcpstleases` | Lister les baux DHCP statiques |
| `--pfwd` | Lister les redirections de ports configurées |
| `--enable-pfwd ID_OR_NAME [...]` | Activer une ou plusieurs redirections par ID ou commentaire exact |
| `--disable-pfwd ID_OR_NAME [...]` | Désactiver une ou plusieurs redirections par ID ou commentaire exact |
| `--delete-pfwd ID_OR_NAME [...]` | Supprimer une ou plusieurs redirections par ID ou commentaire exact |
| `--enable-all-pfwds` | Activer toutes les redirections de ports |
| `--disable-all-pfwds` | Désactiver toutes les redirections de ports |
| `--delete-all-pfwds` | Supprimer toutes les redirections de ports |
| `--load-yaml LOAD_YAML` | Charger / remplacer en masse les redirections depuis un fichier YAML |

### Appels et contacts

| Option | Description |
| :--- | :--- |
| `--clist` | Lister tout le journal d'appels |
| `--cnew` | Lister les appels non lus / nouveaux |
| `--cread` | Marquer tous les appels comme lus |
| `--contacts` | Lister les contacts Freebox |

### Stockage et téléchargements

| Option | Description |
| :--- | :--- |
| `--dlist` | Lister les disques de stockage connectés |
| `--dspace` | Vérifier l'espace disque disponible |
| `--tlist` | Lister les téléchargements / tâches en cours |

### Formats de sortie et archivage SQLite local

| Option | Description |
| :--- | :--- |
| `-j` | Sortie brute au format JSON |
| `--csv` | Exporter la sortie au format CSV (séparateur point-virgule) |
| `--yaml` | Exporter les redirections de ports au format YAML |
| `--save` | Sauvegarder les résultats actuels dans la base SQLite locale (`fbxosctrl.db`) |
| `--archive` | Interroger les données sauvegardées depuis l'archive SQLite (100 % hors ligne) |
| `--restore` | Restaurer la configuration depuis l'archive SQLite locale |

---

## Développement et tests

Installer les outils de développement et lancer l'analyse statique (`flake8`) ainsi que les tests unitaires (`pytest`) :

```bash
pip install flake8 pytest
flake8 . --count --show-source --statistics
pytest -v
```

---

## Crédits et remerciements

* **Projet original :** [skimpax/fbxosctrl](https://github.com/skimpax/fbxosctrl) — Créé et maintenu par **skimpax**. Ce fork s'appuie sur son implémentation initiale du client API REST Freebox OS.

## Licence

Ce projet est distribué sous licence **GNU General Public License (GPL)**.
