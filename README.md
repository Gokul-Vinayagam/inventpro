<div align="center">

# InventPro

**Offline-First Inventory Management & POS Billing System for Small Businesses**

[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.0-000000?logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![SQLite](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20Linux%20%7C%20macOS-blue)](#quick-start)
[![Offline-First](https://img.shields.io/badge/Mode-Offline--First-14b8a6)](#data--privacy)
[![CI](https://github.com/Gokul-Vinayagam/inventpro/actions/workflows/ci.yml/badge.svg)](https://github.com/Gokul-Vinayagam/inventpro/actions/workflows/ci.yml)
[![Latest Release](https://img.shields.io/github/v/release/Gokul-Vinayagam/inventpro)](https://github.com/Gokul-Vinayagam/inventpro/releases/latest)

<br />

<img src="docs/screenshots/dashboard.png" alt="InventPro Dashboard" width="900" />

<br />
<br />

**[Live Website](https://inventproonline.web.app/)** · **[Download for Windows](https://github.com/Gokul-Vinayagam/inventpro/releases/latest)** · **[User Guide](docs/user-guide.md)** · **[Report a Bug](https://github.com/Gokul-Vinayagam/inventpro/issues/new?template=bug_report.md)**

</div>

---

## Why InventPro?

Small retail shops and local businesses often avoid inventory and billing software because cloud tools charge recurring fees, require constant internet connectivity, or store sensitive sales and customer credit records on third-party servers.

**InventPro** solves this by running a local Flask + SQLite web application directly on the shop computer:

- **Zero internet required for daily operations** — Bootstrap, Bootstrap Icons, and Apache ECharts are bundled locally under `static/vendor/`.
- **Private local storage** — inventory, invoices, lending ledgers, and database backups remain on the user's machine.
- **No subscriptions or server administration** — launch from `InventPro.exe` or `python app.py` and the browser opens automatically to `http://127.0.0.1:5000`.

---

## Feature Overview

| Module | Capabilities | Key Routes |
| --- | --- | --- |
| **Authentication & Isolation** | Local account registration/login, Werkzeug password hashing, persisted random `SECRET_KEY`, strict `user_id` scoping across all records | `/login`, `/register`, `/logout` |
| **Dashboard KPIs** | Live cards for total products, low-stock count, today's sales/profit, monthly sales, top-selling product of the month, pending lending, and recent bills | `/dashboard` |
| **Inventory & Custom Columns** | Product CRUD, low-stock thresholds, `.xlsx`/`.xls` Excel import, dynamic user-defined columns (add/rename/delete) with Excel auto-mapping | `/products`, `/products/columns`, `/products/import` |
| **POS Billing & Barcode Scanner** | Multi-item cart, keyboard-wedge barcode scanning, discount support, `BILL-YYYYMMDD-NNNN` invoice numbering, automatic stock deduction, printable receipt | `/billing`, `/scan-barcode/<barcode>`, `/bills` |
| **Customer Purchase History** | Automatic customer ledger grouped by phone number from billing data with lifetime spend and itemized invoice history | `/customer-history` |
| **Lending / Credit Ledger** | Customer credit accounts, cash or stock-linked borrow entries, payment recording, live `remaining_balance` (`total_borrowed - total_paid`), manual WhatsApp `wa.me` reminders | `/lending` |
| **Restock Reminder** | Low-stock alert view and reorder planning checklist with estimated purchase costs; **planning-only** (does not alter stock quantities) | `/restock` |
| **Expiry Alerts** | Categorizes products into Already Expired, Expiring Within 5 Days, and Expiring in 6–10 Days with safe product removal | `/expiry` |
| **Suppliers** | Supplier directory (name, phone, email, address, notes) linked to products via `supplier_id` | `/suppliers` |
| **Analytics** | Daily Profit Dashboard, 30-day sales/profit trend, 12-month revenue/profit bars, category breakdown donut, and top-selling products (Apache ECharts) | `/analytics` |
| **Backup & Restore** | Timestamped `.db` snapshots in `<DATA_DIR>/backups/` and validated SQLite restore with automatic schema migration | `/backup`, `/restore` |

### Screenshots

<details open>
<summary><strong>Dashboard & Authentication</strong></summary>

| Login | Dashboard |
| --- | --- |
| ![Login Screen](docs/screenshots/login.png) | ![Dashboard KPIs](docs/screenshots/dashboard.png) |

</details>

<details open>
<summary><strong>Analytics & Credit / Lending</strong></summary>

| Analytics Dashboard (Apache ECharts) | Lending Ledger & WhatsApp Reminder |
| --- | --- |
| ![Analytics Dashboard](docs/screenshots/analytics.png) | ![Lending Detail](docs/screenshots/lending-detail.png) |

</details>

<details open>
<summary><strong>Restock Planning & Customer History</strong></summary>

| Restock Reminder (Planning-Only) | Customer Purchase History |
| --- | --- |
| ![Restock Reminder](docs/screenshots/restock-reminder.png) | ![Customer History](docs/screenshots/customer-history.png) |

</details>

---

## Architecture Overview

InventPro uses a modular Flask blueprint architecture with local vendored frontend assets and a per-user SQLite database. For deeper details, see [docs/architecture.md](docs/architecture.md) and [docs/database-schema.md](docs/database-schema.md).

```mermaid
flowchart LR
    Browser["Local Browser<br/>(http://127.0.0.1:5000)"]
    Flask["Flask App (app.py)<br/>Flask-Login + Blueprints"]
    Static["Static Assets<br/>(static/vendor/*, css, js)"]
    Routes["10 Route Blueprints<br/>(routes/*.py)"]
    ORM["SQLAlchemy ORM<br/>(models.py)"]
    SQLite["SQLite Database<br/>(%APPDATA%/InventPro or ~/.inventpro)"]
    WhatsApp["WhatsApp Web / Desktop<br/>(wa.me links — manual user send)"]

    Browser -->|HTTP Requests| Flask
    Browser -->|Offline CSS/JS/Fonts| Static
    Flask --> Routes
    Routes --> ORM
    ORM -->|PRAGMA foreign_keys=ON| SQLite
    Browser -.->|Optional external link| WhatsApp
```

### Database Entity Relationship Diagram

Derived directly from [`models.py`](models.py):

```mermaid
erDiagram
    users ||--o{ product_columns : defines
    users ||--o{ products : owns
    users ||--o{ bills : creates
    users ||--o{ customers : tracks
    suppliers ||--o{ products : supplies
    bills ||--o{ bill_items : contains
    products ||--o{ bill_items : referenced_by
    products ||--o{ restock_reminders : planned_in
    products ||--o{ borrow_transactions : lent_in
    customers ||--o{ borrow_transactions : accrues
    customers ||--o{ payments : pays

    users {
        int id PK
        string username UK
        string password_hash
        datetime created_at
    }
    product_columns {
        int id PK
        int user_id FK
        string col_key
        string col_label
        datetime created_at
    }
    suppliers {
        int id PK
        int user_id
        string name
        string phone
        string email
        text address
        text notes
        datetime created_at
    }
    products {
        int id PK
        int user_id FK
        string name
        string model
        string category
        int quantity
        float cost_price
        float selling_price
        int restock_threshold
        string barcode
        date expiry_date
        int supplier_id FK
        text extra_data
        datetime created_at
        datetime updated_at
    }
    bills {
        int id PK
        int user_id FK
        string bill_number UK
        string customer_name
        string customer_phone
        float subtotal
        float discount
        float final_total
        float profit
        datetime bill_date
        datetime created_at
    }
    bill_items {
        int id PK
        int bill_id FK
        int product_id FK
        int user_id
        string product_name
        int quantity
        float unit_price
        float cost_price
        float total_price
        float profit
    }
    customers {
        int id PK
        int user_id FK
        string name
        string phone
        string email
        text address
        float total_borrowed
        float total_paid
        datetime created_at
    }
    borrow_transactions {
        int id PK
        int customer_id FK
        int user_id
        int product_id FK
        string product_name
        int quantity
        float unit_price
        float total_amount
        text note
        datetime transaction_date
    }
    payments {
        int id PK
        int customer_id FK
        int user_id
        float amount
        text note
        datetime payment_date
    }
    restock_reminders {
        int id PK
        int product_id FK
        string product_name
        int user_id
        int quantity_needed
        float purchase_price
        float total_cost
        string supplier
        text note
        boolean is_done
        datetime created_at
    }
```

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| **Backend** | Python (3.10–3.12), Flask 3.0.0, Flask-Login 0.6.3, Flask-SQLAlchemy 3.1.1, Werkzeug 3.0.1 |
| **Database** | SQLite (with `PRAGMA foreign_keys=ON` and automatic schema upgrade on startup) |
| **Excel Import** | pandas 2.1.4, openpyxl 3.1.2 |
| **Frontend & Charts** | Jinja2, Bootstrap 5.3.2, Bootstrap Icons 1.11.3, Apache ECharts 5.4.3 (all vendored locally) |
| **Windows Packaging** | PyInstaller 6.3.0 (`--onefile`), Inno Setup 6 |
| **Quality & CI** | pytest, Ruff, GitHub Actions |

---

## Quick Start

### Option A: Windows Installer / Standalone Executable

1. Download `InventoryPOS_Setup.exe` (wizard installer) or `InventPro.exe` (portable single-file executable) from the **[Latest GitHub Release](https://github.com/Gokul-Vinayagam/inventpro/releases/latest)**, along with `SHA256SUMS.txt`.
2. Verify the downloaded file checksum in PowerShell before running:
   ```powershell
   Get-FileHash .\InventPro.exe -Algorithm SHA256
   ```
   Compare the output hash against the matching entry in `SHA256SUMS.txt`.
3. Run the installer or double-click `InventPro.exe`. InventPro starts locally and opens `http://127.0.0.1:5000` in your default browser.

> **SmartScreen Notice:** Community-built executables in Releases are unsigned, so Windows Defender SmartScreen or antivirus software may display a warning on first launch. Verify the SHA-256 checksum first, then choose **More info → Run anyway** if you trust the build.

---

### Option B: Run from Source

#### Windows (PowerShell / Command Prompt)

```powershell
git clone https://github.com/Gokul-Vinayagam/inventpro.git
cd inventpro
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

You can also launch the app via [`scripts/run.bat`](scripts/run.bat) after activating or creating `venv\`.

#### Linux / macOS

```bash
git clone https://github.com/Gokul-Vinayagam/inventpro.git
cd inventpro
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python app.py
```

The server binds to `http://127.0.0.1:5000` and automatically opens your browser.

---

### Option C: Build the Windows Executable Yourself

See [docs/build-windows.md](docs/build-windows.md) for full details, or run:

```powershell
pip install -r requirements-dev.txt
python scripts/build_exe.py
```

This creates `dist\InventPro.exe`. To wrap it into `dist\InventoryPOS_Setup.exe` with Inno Setup 6:

```powershell
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer\InventoryPOS_Setup.iss
```

---

## Usage Guide

1. **First run & account setup**: Register a local username and password on `/register`, then sign in. Each user account has strictly isolated data.
2. **Add products & custom columns**: Add items under **Products**, optionally define custom columns (`Products → Columns`), or import `.xlsx` / `.xls` sheets (`Products → Import Excel`).
3. **Scan barcodes & create bills**: Open **New Bill**, scan a barcode with any keyboard-wedge scanner (queries `/scan-barcode/<barcode>`) or search by name, enter optional customer name/phone and discount, and click **Generate Bill** (`BILL-YYYYMMDD-NNNN`). Stock is deducted automatically and a printable invoice opens via **View & Print**.
4. **Lending & manual WhatsApp reminders**: Create customer accounts under **Lending**, record **Add Borrow** entries and **Record Payment** repayments (`remaining_balance = total_borrowed - total_paid`), and click **Send WhatsApp** to open a pre-filled `wa.me` link in your browser (press send manually in WhatsApp). You can also share POS bills from **New Bill** via **Send Bill**.
5. **Backup & restore**: Click **Backup DB** in the sidebar or dashboard to save a timestamped copy under `<DATA_DIR>/backups/`. Use `/restore` with a valid `.db` backup file to restore (restart the app afterwards).

For full workflow instructions, see [docs/user-guide.md](docs/user-guide.md).

---

## Configuration

| Setting | Default | Description |
| --- | --- | --- |
| `INVENTPRO_DATA_DIR` | Windows: `%APPDATA%\InventPro`<br/>Linux/macOS: `~/.inventpro` | Directory for `inventory_system.db`, `.secret_key`, and `backups/` |
| `INVENTPRO_SECRET_KEY` | Auto-generated in `<DATA_DIR>/.secret_key` | Flask session signing key override |
| `INVENTPRO_HOST` | `127.0.0.1` | Host interface to bind |
| `INVENTPRO_PORT` | `5000` | Port for the local HTTP server |
| `INVENTPRO_NO_BROWSER` | Unset (`0`) | Set to `1` to disable automatic browser launch on startup |

---

## Data & Privacy

- **100% local persistence**: All database tables (`inventory_system.db`), session keys, and `.db` backups live strictly on the local machine.
- **No external asset CDNs**: Bootstrap 5.3.2, Bootstrap Icons 1.11.3, and Apache ECharts 5.4.3 are served locally from `static/vendor/`.
- **No telemetry**: InventPro makes zero background analytics or cloud sync calls.
- **Optional WhatsApp links**: Clicking **Send Bill** or **Send WhatsApp** opens a `https://wa.me/...` URL in your browser; internet access is required only at that moment, and messages are never sent automatically.

---

## Project Structure

```text
inventpro/
├── app.py                              # Flask factory, persistence paths, schema upgrade, backup/restore
├── models.py                           # SQLAlchemy models (10 tables)
├── routes/
│   ├── auth.py                         # Register, login, logout
│   ├── dashboard.py                    # KPI cards, low stock, pending payments, recent bills
│   ├── products.py                     # Product CRUD, barcode lookup, dynamic columns, Excel import
│   ├── billing.py                      # POS billing, invoice generation, bill list & print view
│   ├── analytics.py                    # Daily profit API and ECharts analytics data
│   ├── lending.py                      # Customer lending ledger, borrow & payment tracking
│   ├── restock_reminder.py             # Planning-only restock reminders
│   ├── expiry.py                       # Expiry alerts (expired, <=5 days, 6-10 days)
│   ├── supplier.py                     # Supplier CRUD & product linkage
│   └── customer_history.py             # Customer purchase history aggregated from bills
├── templates/                          # Jinja2 HTML templates per module
├── static/
│   ├── css/main.css
│   ├── js/main.js
│   ├── img/icon.ico
│   └── vendor/                         # Local Bootstrap 5.3.2, Bootstrap Icons 1.11.3, ECharts 5.4.3
├── docs/
│   ├── screenshots/                    # Application screenshots
│   ├── architecture.md
│   ├── database-schema.md
│   ├── user-guide.md
│   └── build-windows.md
├── installer/
│   └── InventoryPOS_Setup.iss          # Inno Setup 6 Windows installer script
├── scripts/
│   ├── build_exe.py                    # PyInstaller --onefile build helper
│   └── run.bat                         # Windows quick launcher
├── tests/
│   ├── conftest.py
│   └── test_inventpro.py               # Core workflow & migration pytest suite
├── .github/
│   ├── workflows/
│   │   ├── ci.yml                      # Ruff + pytest across Python 3.10, 3.11, 3.12
│   │   └── release.yml                 # Automated Windows .exe & installer GitHub Release
│   ├── ISSUE_TEMPLATE/
│   └── PULL_REQUEST_TEMPLATE.md
├── CHANGELOG.md
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── SECURITY.md
├── LICENSE
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

---

## Roadmap

- Optional PostgreSQL backend configuration alongside SQLite
- Versioned REST API with JWT authentication for external integrations
- Role-based access control (owner vs cashier permissions)
- Multi-branch inventory synchronization
- Progressive Web App (PWA) mobile/tablet POS enhancements
- ML-assisted demand forecasting based on historical local sales

---

## Known Limitations

- **Single-machine SQLite**: Designed for local single-shop desktop usage rather than concurrent multi-device network writes.
- **Manual WhatsApp sending**: There is no automated SMS gateway or WhatsApp Business API integration; `wa.me` opens a pre-filled message that the user sends manually.
- **Default phone country code**: Phone numbers entered without a leading `+` prefix default to `+91` when constructing `wa.me` links.
- **Unsigned Windows binaries**: Pre-built Windows executables may trigger Windows Defender SmartScreen warnings until signed with a code-signing certificate.

---

## Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) and our [Code of Conduct](CODE_OF_CONDUCT.md) before submitting a pull request.

## License

Released under the [MIT License](LICENSE). Copyright (c) 2026 Gokul Vinayagam.

---

<div align="center">

Built by **Gokul Vinayagam** (B.Tech AI & Data Science, B.S. Abdur Rahman Crescent Institute of Science and Technology, Class of 2027)

[Website](https://inventproonline.web.app/) · [GitHub](https://github.com/Gokul-Vinayagam) · [Email](mailto:gokul.techster@gmail.com)

<sub>Powered by Gokul</sub>

</div>
