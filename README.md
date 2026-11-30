# fbxosctrl

[![GitHub Release](https://shields.io/github/v/release/afer92/fbxosctrl?style=flat-square&logo=github)](https://github.com)
[![Lint & Tests (flake8 + pytest)](https://github.com/afer92/fbxosctrl/actions/workflows/lint.yml/badge.svg)](https://github.com/afer92/fbxosctrl/actions/workflows/lint.yml)
[![Python 3.8+](https://shields.io/badge/python-3.8+-blue.svg?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![License: GPL](https://shields.io/badge/License-GPL-green.svg?style=flat-square)](https://gnu.org)

Command-line utility and Python library to monitor and control a **Freebox OS** server (Freebox Revolution, Pop, Delta, Ultra) via its local REST API.

---

## Features

- **System & Connection Monitoring**: View system info, temperatures, uptime (`--sinfo`), Ethernet status (`--einfo`), and xDSL/FTTH line metrics (`--linfo`).
- **Wi-Fi Control**: Check or toggle Wi-Fi radio (`--wrstatus`, `--wron`, `--wroff`) and Wi-Fi planning (`--wpstatus`, `--wpon`, `--wpoff`).
- **DHCP & Port Forwarding Management**: List active and static DHCP leases (`--dhcpleases`, `--dhcpstleases`), list or bulk-manage port forwardings (`--pfwd`, `--load-yaml`), and restore configurations from local archives.
- **Calls & Contacts**: List call logs (`--clist`, `--cnew`), mark calls as read (`--cread`), and inspect contacts (`--contacts`).
- **Storage & Downloads**: Check connected drives (`--dlist`, `--dspace`) and active downloads (`--tlist`).
- **Multiple Output & Archive Formats**:
  - Human-readable terminal output (default)
  - Raw JSON output (`-j`)
  - **Native CSV export (`--csv`)** (semicolon-delimited, ready for Excel/LibreOffice)
  - Local SQLite archiving (`--save`, `--archive`, `--restore`) with **100% offline support** when using `--archive`.

---

## Installation

1. **Clone the repository:**
   ```bash
   git clone https://github.com
   cd fbxosctrl
   ```

2. **Create a virtual environment and install dependencies:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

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

### Exporting Data (`--csv` and `-j`)
```bash
# Export active DHCP leases to CSV
python3 fbxosctrl.py -c ~/.fbxosctrl --dhcpleases --csv > dhcp_leases.csv

# Export static DHCP leases to CSV
python3 fbxosctrl.py -c ~/.fbxosctrl --dhcpstleases --csv > static_leases.csv

# Export port forwardings to CSV
python3 fbxosctrl.py -c ~/.fbxosctrl --pfwd --csv > port_forwardings.csv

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

---

## Development & Testing

Install development tools and run linting (`flake8`) and unit tests (`pytest`):

```bash
pip install flake8 pytest
flake8 . --count --show-source --statistics
pytest -v
```

---

## License

This project is licensed under the **GNU General Public License (GPL)**.
