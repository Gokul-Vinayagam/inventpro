# InventPro User Guide

## 1. First Launch & Registration

1. Start InventPro (`InventPro.exe`, `scripts\run.bat`, or `python app.py`).
2. Your browser opens automatically to `http://127.0.0.1:5000`.
3. Click **Register here**, enter a username (minimum 3 characters) and password (minimum 6 characters), then log in.
4. Each registered account has strictly isolated inventory, bills, suppliers, lending records, and analytics.

## 2. Managing Inventory & Custom Columns

- **Add / Edit Products**: Go to **Products → Add Product** to enter name, model, category, quantity, cost price, selling price, restock threshold, optional barcode, expiry date, and supplier.
- **Custom Columns**: Open **Products → Columns** to add, rename, or delete custom attributes (e.g. `Brand`, `Size`, `Color`).
- **Excel Import**: Open **Products → Import Excel** and upload an `.xlsx` or `.xls` file. Standard columns (`name`, `model`, `category`, `quantity`, `cost_price`, `selling_price`, `restock_threshold`, `barcode`, `expiry_date`) and headers matching your custom columns are imported automatically.

## 3. POS Billing & Barcode Scanning

1. Open **New Bill**.
2. Scan a barcode using a keyboard-wedge USB/Bluetooth scanner into the **Scan barcode here** box (which triggers `/scan-barcode/<barcode>` on Enter), or search products by name.
3. Adjust quantities, customer name, optional phone number, and discount (`₹`).
4. Click **Generate Bill** to create an invoice (`BILL-YYYYMMDD-NNNN`) and automatically deduct stock.
5. Click **View & Print** to open the printable receipt, or **Send Bill** to open a pre-filled `wa.me` WhatsApp link in a new tab (if no country code is entered, `+91` is prepended).

## 4. Customer History, Lending & WhatsApp Reminders

- **Customer History**: Automatically aggregates purchase totals and invoices from bills that include a customer phone number.
- **Lending / Credit**: Add credit customers under **Lending**, record **Add Borrow** entries (cash or product-linked, which deducts product stock), and log repayments via **Record Payment**. Remaining balance equals `total_borrowed - total_paid`.
- **WhatsApp Reminder**: On a customer's lending page, when a phone number is saved and `remaining_balance > 0`, click **Send WhatsApp** to open a pre-filled `wa.me` payment reminder for manual sending.

## 5. Restock Reminders, Expiry Alerts & Suppliers

- **Restock Reminder**: Lists items at or below `restock_threshold` and lets you save reorder checklists. Adding a reminder is **planning-only** and does **not** alter product stock.
- **Expiry Alerts**: Groups products with expiry dates into **Already Expired**, **Expiring Within 5 Days**, and **Expiring in 6–10 Days**.
- **Suppliers**: Store supplier contacts and link them to products.

## 6. Database Backup & Restore

- Click **Backup DB** in the sidebar or Dashboard Quick Actions to save a timestamped snapshot in `<DATA_DIR>/backups/inventpro_backup_YYYYMMDD_HHMMSS.db`.
- To restore, upload a valid `.db` backup file through the `/restore` endpoint (restart the app after restoring).
