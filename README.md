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

### Convenience Shell Wrapper (`fbxosctrl.sh`)

To avoid typing `python3 fbxosctrl.py -c ~/.fbxosctrl` and activating the virtual environment on every run, you can use the included `fbxosctrl.sh` wrapper script:

```bash
# 1. Make the wrapper executable
chmod +x fbxosctrl.sh

# 2. (Optional) Create a global symlink in your PATH
sudo ln -sf "\$(pwd)/fbxosctrl.sh" /usr/local/bin/fbxosctrl

# 3. Run commands directly from anywhere
fbxosctrl --sinfo
fbxosctrl --ip                  # Shortcut for --dhcpleases (compact IP/lease list)
fbxosctrl --pfwd --yaml > port_forwardings.yaml
fbxosctrl --dhcpleases --csv > dhcp_leases.csv
```

> **Tip:** The wrapper automatically uses `.venv/bin/python` (if present), defaults to `~/.fbxosctrl` as the configuration directory, and provides the `--ip` shortcut to quickly list connected/disconnected DHCP leases (also compatible with `--archive`). You can override the configuration path anytime using `-c /custom/path` or the `FBXOSCTRL_CONF` environment variable.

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
