# Changelog

All notable changes to InventPro will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.0.0] - 2026-12-14

### Added
- Barcode scanner support in POS billing via keyboard-wedge input and `/scan-barcode/<barcode>`.
- Dynamic custom product columns (`ProductColumn`) with add, rename, delete, and Excel auto-mapping.
- Expiry alerts module (`/expiry`) categorizing expired items, 0-5 day alerts, and 6-10 day alerts with safe product deletion.
- Supplier management (`/suppliers`) with product linkage (`supplier_id` foreign key).
- Customer purchase history (`/customer-history`) aggregated from billing records with phone numbers.
- Planning-only Restock Reminder module (`RestockReminder`) that tracks reorder quantities and cost estimates without modifying inventory stock.
- Daily Profit Dashboard (`/analytics/daily-profit`) alongside 30-day, 12-month, category, and top-product Apache ECharts charts.
- Manual WhatsApp bill sending (`wa.me`) from POS billing and WhatsApp payment reminders from customer lending pages.
- Local vendor bundling of Bootstrap 5.3.2, Bootstrap Icons 1.11.3 (including fonts), and Apache ECharts 5.4.3 in `static/vendor/` for zero-internet operation.
- Lightweight startup SQLite schema upgrade (`upgrade_schema`) for migrating older v1 databases (`barcode`, `expiry_date`, `supplier_id`, `extra_data`, `customer_phone`, and legacy `restock` table rename).
- Persistent per-user data storage (`%APPDATA%\InventPro` on Windows, `~/.inventpro` elsewhere, overridable via `INVENTPRO_DATA_DIR`) and `resource_path()` resolution for PyInstaller `--onefile`.
- Persisted random `SECRET_KEY` generation with `INVENTPRO_SECRET_KEY` environment override.
- Automated `pytest` suite and GitHub Actions CI/Release workflows.

### Fixed
- Removed duplicate `/billing/products/search` route definition in `routes/billing.py` that caused a Flask endpoint collision on startup.
- Fixed PyInstaller `--onefile` database persistence and bundled static/template path lookup.
- Hardened `/restore` to validate SQLite file headers, dispose open DB connections before overwrite, and run schema migrations.
- Enforced `user_id` ownership checks when linking suppliers on products or products on borrow transactions.
- Fixed NaN string conversion and missing numeric values during Excel product import.
- Fixed product names containing apostrophes in POS billing search selection and quotes in lending WhatsApp scripts.

### Removed
- Removed unused v1 stock-mutating `routes/restock.py`, `templates/restock/index.html`, and unused `BillCustomer` model.

## [1.0.0] - 2026-04-05

### Added
- Initial release of InventPro offline-first inventory & billing POS.
- Local registration/login authentication with Werkzeug password hashing and per-user data isolation.
- Dashboard KPIs (total products, low stock count, today's sales/profit, monthly sales, top product).
- Product CRUD and `.xlsx` Excel import.
- POS billing with `BILL-YYYYMMDD-NNNN` numbering, automatic stock deduction, printable invoice view, and bill management.
- Customer lending/credit ledger (`total_borrowed`, `total_paid`, `remaining_balance`).
- SQLite backup and restore endpoints plus initial PyInstaller/Inno Setup packaging scripts.
