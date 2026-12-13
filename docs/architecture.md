# Architecture Overview

InventPro is a monolithic, offline-first Flask application backed by a local SQLite database and server-rendered Jinja2 templates paired with locally vendored Bootstrap 5, Bootstrap Icons, and Apache ECharts assets.

## System Architecture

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

## Runtime & Packaging Flow

1. **Asset resolution (`resource_path`)**:
   - When running from source, `resource_path()` resolves `templates/` and `static/` relative to `app.py`.
   - When packaged with PyInstaller (`--onefile`), `sys._MEIPASS` is used so bundled templates, stylesheets, and vendored Bootstrap/ECharts assets load from inside the bundle.
2. **Persistent storage (`get_data_dir`)**:
   - The SQLite database (`inventory_system.db`), `.secret_key`, and `backups/` live outside temporary extraction directories:
     - Override: `INVENTPRO_DATA_DIR`
     - Windows: `%APPDATA%\InventPro`
     - Linux / macOS: `~/.inventpro`
3. **Startup initialization (`create_app` & `upgrade_schema`)**:
   - Configures Flask-Login (`auth.login` view) and SQLite `PRAGMA foreign_keys=ON`.
   - Runs idempotent schema upgrades before and after `db.create_all()` so v1 databases gain `barcode`, `expiry_date`, `supplier_id`, `extra_data`, `customer_phone`, and renamed `restock_reminders` cleanly.
4. **Blueprint organization**:
   - `auth_bp` (`/login`, `/register`, `/logout`)
   - `dashboard_bp` (`/dashboard`)
   - `products_bp` (`/products`, `/products/add`, `/products/edit/<id>`, `/products/delete/<id>`, `/scan-barcode/<barcode>`, `/products/columns`, `/products/import`, `/products/search-json`)
   - `billing_bp` (`/billing`, `/billing/create`, `/bills`, `/bills/<id>`, `/bills/delete/<id>`, `/billing/products/search`)
   - `analytics_bp` (`/analytics`, `/analytics/data`, `/analytics/daily-profit`)
   - `lending_bp` (`/lending`, `/lending/add_customer`, `/lending/customer/<id>`, `/lending/borrow`, `/lending/payment`, `/lending/delete_customer/<id>`)
   - `restock_reminder_bp` (`/restock`, `/restock/add`, `/restock/done/<id>`, `/restock/delete/<id>`)
   - `expiry_bp` (`/expiry`, `/expiry/delete/<id>`)
   - `supplier_bp` (`/suppliers`, `/suppliers/add`, `/suppliers/edit/<id>`, `/suppliers/delete/<id>`)
   - `customer_history_bp` (`/customer-history`, `/customer-history/<phone>`, `/customer-history/delete/<phone>`)
   - Core app routes: `/` (redirect), `/backup`, `/restore`.

## Multi-User Data Isolation

Each registered local user receives a row in `users`. All user-owned tables carry a `user_id` column and every route filters records by `current_user.id`. Bill numbers (`BILL-YYYYMMDD-NNNN`) have a global `UNIQUE` constraint in `bills` and sequence across the database to prevent collisions between local accounts.
