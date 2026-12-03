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
sudo ln -sf "$(pwd)/fbxosctrl.sh" /usr/local/bin/fbxosctrl

# 3. Exécuter les commandes directement depuis n'importe où
fbxosctrl --sinfo
fbxosctrl --pfwd --yaml > port_forwardings.yaml
fbxosctrl --dhcpleases --csv > dhcp_leases.csv
```

> **Astuce :** Le wrapper utilise automatiquement `.venv/bin/python` (s'il est présent) et définit `~/.fbxosctrl` comme répertoire de configuration par défaut. Vous pouvez surcharger ce chemin à tout moment avec `-c /autre/chemin` ou via la variable d'environnement `FBXOSCTRL_CONF`.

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

---

# fbxosctrl

🇬🇧 **English** | 🇫🇷 [Français](README.fr.md)

Command-line utility and Python library to monitor and control a **Freebox OS** server (Freebox Revolution, Pop, Delta, Ultra) via its local REST API.

> **Note:** This repository is a fork of [skimpax/fbxosctrl](https://github.com/skimpax/fbxosctrl), originally created by **skimpax**.

[![GitHub Release](https://shields.io/github/v/release/afer92/fbxosctrl?style=flat-square&logo=github)](https://github.com/afer92/fbxosctrl/releases)
[![Lint & Tests (flake8 + pytest)](https://github.com/afer92/fbxosctrl/actions/workflows/lint.yml/badge.svg)](https://github.com/afer92/fbxosctrl/actions/workflows/lint.yml)
[![Python 3.8+](https://shields.io/badge/python-3.8+-blue.svg?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![License: GPL](https://shields.io/badge/License-GPL-green.svg?style=flat-square)](https://gnu.org)

---

## Features

- **System & Network Monitoring**: Real-time metrics for hardware info, temperatures, uptime (`--sinfo`), Ethernet status (`--einfo`), and xDSL/FTTH links (`--linfo`).
- **Wireless Management**: Status and control for Wi-Fi radios (`--wrstatus`, `--wron`, `--wroff`) and operational schedules (`--wpstatus`, `--wpon`, `--wpoff`).
- **Network & Access Control**: DHCP lease tracking (`--dhcpleases`, `--dhcpstleases`), targeted or bulk port forwarding management (`--pfwd`, `--enable-pfwd`, `--disable-pfwd`, `--delete-pfwd`, `--load-yaml`), and local backup restoration.
- **Communications & Directory**: Call log inspection (`--clist`, `--cnew`), marking calls as read (`--cread`), and contact browsing (`--contacts`).
- **Storage & Tasks**: Drive health monitoring (`--dlist`, `--dspace`) and download task tracking (`--tlist`).
- **Flexible Export & Archiving**: Support for terminal output, JSON (`-j`), CSV (`--csv`), YAML port forwarding config (`--yaml`), and SQLite database saving/restoring (`--save`, `--archive`, `--restore`).

---

## Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com/afer92/fbxosctrl.git
   cd fbxosctrl
   ```

2. **Create a virtual environment and install dependencies:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

### Convenience Shell Wrapper (`fbxosctrl.sh`)

To avoid typing `python3 fbxosctrl.py -c ~/.fbxosctrl` and activating the virtual environment on every run, you can use the included `fbxosctrl.sh` wrapper script:

```bash
# 1. Make the wrapper executable
chmod +x fbxosctrl.sh

# 2. (Optional) Create a global symlink in your PATH
sudo ln -sf "$(pwd)/fbxosctrl.sh" /usr/local/bin/fbxosctrl

# 3. Run commands directly from anywhere
fbxosctrl --sinfo
fbxosctrl --pfwd --yaml > port_forwardings.yaml
fbxosctrl --dhcpleases --csv > dhcp_leases.csv
```

> **Tip:** The wrapper automatically uses `.venv/bin/python` (if present) and defaults to `~/.fbxosctrl` as the configuration directory. You can override this path anytime using `-c /custom/path` or the `FBXOSCTRL_CONF` environment variable.

---

## Initial Setup & Registration

Before running commands, register the application once against your Freebox Server:

```bash
mkdir -p ~/.fbxosctrl
python3 fbxosctrl.py -c ~/.fbxosctrl --regapp
```

1. Approve the authorization request directly on your **Freebox Server LCD/touchscreen**.
2. Press `Enter` in your terminal to complete registration.
3. *(Optional)* In the Freebox OS web interface (`http://freebox.fr` → *Paramètres de la Freebox* → *Gestion des accès* → *Applications*), grant additional permissions to **Skimpax FbxOSCtrl** if you plan to modify settings (Wi-Fi, port forwardings, call read status).

---

## Usage Examples

### Monitoring & Status
```bash
# System information and temperatures
python3 fbxosctrl.py -c ~/.fbxosctrl --sinfo

# Internet connection status (FTTH / xDSL)
python3 fbxosctrl.py -c ~/.fbxosctrl --linfo

# Wi-Fi radio status
python3 fbxosctrl.py -c ~/.fbxosctrl --wrstatus
```

### Exporting Data (`--csv`, `--yaml`, and `-j`)
```bash
# Export active DHCP leases to CSV
python3 fbxosctrl.py -c ~/.fbxosctrl --dhcpleases --csv > dhcp_leases.csv

# Export static DHCP leases to CSV
python3 fbxosctrl.py -c ~/.fbxosctrl --dhcpstleases --csv > static_leases.csv

# Export port forwardings to CSV or YAML
python3 fbxosctrl.py -c ~/.fbxosctrl --pfwd --csv > port_forwardings.csv
python3 fbxosctrl.py -c ~/.fbxosctrl --pfwd --yaml > port_forwardings.yaml

# Export contacts or call logs to CSV
python3 fbxosctrl.py -c ~/.fbxosctrl --contacts --csv > contacts.csv
python3 fbxosctrl.py -c ~/.fbxosctrl --clist --csv > calls.csv

# Output raw JSON
python3 fbxosctrl.py -c ~/.fbxosctrl --dhcpleases -j
```

### Local SQLite Archiving & Offline Mode
```bash
# Save current DHCP leases into the local SQLite database (fbxosctrl.db)
python3 fbxosctrl.py -c ~/.fbxosctrl --dhcpleases --save

# Query the saved archive completely offline and export to CSV
python3 fbxosctrl.py -c ~/.fbxosctrl --dhcpleases --archive --csv > archived_leases.csv
```

### Port Forwarding Management (`--load-yaml`, `--enable-pfwd`, `--disable-pfwd`, `--delete-pfwd`)

You can manage individual port forwardings by their **numeric ID** or **exact comment**, or apply bulk actions:

```bash
# List port forwardings (shows rule IDs and comments)
python3 fbxosctrl.py -c ~/.fbxosctrl --pfwd

# Enable, disable, or delete specific port forwarding(s) by ID or comment
python3 fbxosctrl.py -c ~/.fbxosctrl --disable-pfwd 3
python3 fbxosctrl.py -c ~/.fbxosctrl --enable-pfwd "Web Server (HTTPS)"
python3 fbxosctrl.py -c ~/.fbxosctrl --delete-pfwd 3 "Old Test Rule"

# Bulk actions on all existing port forwardings
python3 fbxosctrl.py -c ~/.fbxosctrl --enable-all-pfwds
python3 fbxosctrl.py -c ~/.fbxosctrl --disable-all-pfwds
python3 fbxosctrl.py -c ~/.fbxosctrl --delete-all-pfwds

# Replace all port forwardings with those defined in example_ports.yaml
python3 fbxosctrl.py -c ~/.fbxosctrl --load-yaml example_ports.yaml
```

> **Warning:** Running `--load-yaml` will **delete all existing port forwardings** on your Freebox before applying the rules from the YAML file.

#### YAML File Structure (`example_ports.yaml`)

Required fields per entry: `comment`, `wan_port_start`, and `lan_ip`. All other fields are optional.

```yaml
ports:
  - comment: "Web Server (HTTPS)"
    enabled: true          # Optional (default: true)
    ip_proto: "tcp"        # Optional: "tcp" or "udp" (default: "tcp")
    wan_port_start: 443    # Required
    wan_port_end: 443      # Optional (default: same as wan_port_start)
    lan_ip: "192.168.1.10" # Required
    lan_port: 443          # Optional (default: 22)
    src_ip: "0.0.0.0"      # Optional (default: "0.0.0.0")
```

---

## Command-Line Options

### General & Configuration

| Option | Description |
| :--- | :--- |
| `-h`, `--help` | Show help message and exit |
| `--version` | Show program version number and exit |
| `-v` | Enable verbose output |
| `-c CONF_PATH` | Specify the configuration directory (e.g., `~/.fbxosctrl`) |
| `--regapp` | Register the application with the Freebox Server |

### System & Connection Monitoring

| Option | Description |
| :--- | :--- |
| `--sinfo` | Display system information, temperatures, and uptime |
| `--einfo` | Display Ethernet ports status |
| `--linfo` | Display xDSL / FTTH line connection metrics |
| `--reboot` | Reboot the Freebox Server |

### Wi-Fi Control

| Option | Description |
| :--- | :--- |
| `--wrstatus` | Check current Wi-Fi radio status |
| `--wron` | Enable Wi-Fi radio |
| `--wroff` | Disable Wi-Fi radio |
| `--wpstatus` | Check Wi-Fi planning status |
| `--wpon` | Enable Wi-Fi planning |
| `--wpoff` | Disable Wi-Fi planning |

### DHCP & Port Forwarding

| Option | Description |
| :--- | :--- |
| `--dhcpleases` | List active DHCP leases |
| `--dhcpstleases` | List static DHCP leases |
| `--pfwd` | List configured port forwardings |
| `--enable-pfwd ID_OR_NAME [...]` | Enable specific port forwarding(s) by ID or exact comment |
| `--disable-pfwd ID_OR_NAME [...]` | Disable specific port forwarding(s) by ID or exact comment |
| `--delete-pfwd ID_OR_NAME [...]` | Delete specific port forwarding(s) by ID or exact comment |
| `--enable-all-pfwds` | Enable all port forwardings |
| `--disable-all-pfwds` | Disable all port forwardings |
| `--delete-all-pfwds` | Delete all port forwardings |
| `--load-yaml LOAD_YAML` | Load / bulk-manage port forwardings from a YAML file |

### Calls & Contacts

| Option | Description |
| :--- | :--- |
| `--clist` | List all call logs |
| `--cnew` | List unread / new calls |
| `--cread` | Mark calls as read |
| `--contacts` | List Freebox contacts |

### Storage & Downloads

| Option | Description |
| :--- | :--- |
| `--dlist` | List connected storage drives |
| `--dspace` | Check available storage space |
| `--tlist` | List active downloads / tasks |

### Output & Local SQLite Archiving

| Option | Description |
| :--- | :--- |
| `-j` | Output raw JSON format |
| `--csv` | Export output as semicolon-delimited CSV |
| `--yaml` | Export port forwardings in YAML format |
| `--save` | Save current query results into the local SQLite database (`fbxosctrl.db`) |
| `--archive` | Query saved data from the local SQLite archive (100% offline) |
| `--restore` | Restore configuration from local SQLite archives |

---

## Development & Testing

Install development tools and run linting (`flake8`) and unit tests (`pytest`):

```bash
pip install flake8 pytest
flake8 . --count --show-source --statistics
pytest -v
```

---

## Credits & Acknowledgments

* **Original Project:** [skimpax/fbxosctrl](https://github.com/skimpax/fbxosctrl) — Created and maintained by **skimpax**. This fork builds upon their original implementation of the Freebox OS REST API client.

## License

This project is licensed under the **GNU General Public License (GPL)**.
