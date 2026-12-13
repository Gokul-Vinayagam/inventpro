"""Integration and unit tests for InventPro core workflows."""

from datetime import datetime
import os
import re
import sqlite3

from app import create_app, get_secret_key
from models import Bill, Customer, Product, RestockReminder, User, db
from tests.conftest import login_user, register_user


def test_user_registration_and_login(app, client):
    """Users can register locally, log in, and access the dashboard."""
    res = register_user(client, "alice", "pass1234")
    assert res.status_code == 200
    assert b"Account created successfully" in res.data

    with app.app_context():
        user = User.query.filter_by(username="alice").first()
        assert user is not None
        assert user.check_password("pass1234")
        assert not user.check_password("wrong")

    login_res = login_user(client, "alice", "pass1234")
    assert login_res.status_code == 200
    assert b"Dashboard" in login_res.data


def test_multi_user_data_isolation(app, client):
    """Two users cannot read, modify, or look up each other's records."""
    register_user(client, "user_one", "pass1234")
    login_user(client, "user_one", "pass1234")

    client.post(
        "/products/add",
        data={
            "name": "Private Helmet",
            "model": "H-100",
            "category": "Gear",
            "quantity": "10",
            "cost_price": "500",
            "selling_price": "900",
            "restock_threshold": "3",
            "barcode": "8901234567890",
        },
        follow_redirects=True,
    )
    with app.app_context():
        p1 = Product.query.filter_by(name="Private Helmet").first()
        assert p1 is not None
        p1_id = p1.id

    client.get("/logout", follow_redirects=True)

    register_user(client, "user_two", "pass1234")
    login_user(client, "user_two", "pass1234")

    products_page = client.get("/products")
    assert b"Private Helmet" not in products_page.data

    edit_res = client.get(f"/products/edit/{p1_id}")
    assert edit_res.status_code == 404

    scan_res = client.get("/scan-barcode/8901234567890")
    assert scan_res.get_json()["found"] is False


def test_product_crud(app, client):
    """Products can be created, read, updated, and deleted."""
    register_user(client, "shopkeeper", "pass1234")
    login_user(client, "shopkeeper", "pass1234")

    add_res = client.post(
        "/products/add",
        data={
            "name": "Riding Gloves",
            "model": "RG-1",
            "category": "Gear",
            "quantity": "15",
            "cost_price": "300",
            "selling_price": "550",
            "restock_threshold": "5",
            "barcode": "111222333",
        },
        follow_redirects=True,
    )
    assert add_res.status_code == 200
    assert b"Riding Gloves" in add_res.data

    with app.app_context():
        product = Product.query.filter_by(name="Riding Gloves").first()
        assert product is not None
        pid = product.id

    edit_res = client.post(
        f"/products/edit/{pid}",
        data={
            "name": "Riding Gloves Pro",
            "model": "RG-2",
            "category": "Gear",
            "quantity": "20",
            "cost_price": "320",
            "selling_price": "600",
            "restock_threshold": "4",
            "barcode": "111222333",
        },
        follow_redirects=True,
    )
    assert edit_res.status_code == 200
    assert b"Riding Gloves Pro" in edit_res.data

    del_res = client.post(f"/products/delete/{pid}", follow_redirects=True)
    assert del_res.status_code == 200
    with app.app_context():
        assert db.session.get(Product, pid) is None


def test_bill_creation_deducts_stock_and_formats_bill_number(app, client):
    """Creating a POS bill deducts product stock and generates BILL-YYYYMMDD-NNNN."""
    register_user(client, "cashier", "pass1234")
    login_user(client, "cashier", "pass1234")

    client.post(
        "/products/add",
        data={
            "name": "Brake Pad",
            "quantity": "12",
            "cost_price": "100",
            "selling_price": "250",
            "restock_threshold": "3",
        },
    )
    with app.app_context():
        pid = Product.query.filter_by(name="Brake Pad").first().id

    res = client.post(
        "/billing/create",
        json={
            "items": [{"product_id": pid, "quantity": 4}],
            "customer_name": "Arjun",
            "customer_phone": "9876543210",
            "discount": 50,
        },
    )
    payload = res.get_json()
    assert payload["success"] is True

    today_str = datetime.utcnow().strftime("%Y%m%d")
    assert re.match(rf"^BILL-{today_str}-\d{{4}}$", payload["bill_number"])

    with app.app_context():
        product = db.session.get(Product, pid)
        bill = db.session.get(Bill, payload["bill_id"])
        assert product.quantity == 8
        assert bill.subtotal == 1000.0
        assert bill.discount == 50.0
        assert bill.final_total == 950.0
        assert bill.profit == 550.0


def test_lending_remaining_balance_after_borrow_and_payment(app, client):
    """Customer remaining_balance equals total_borrowed minus total_paid."""
    register_user(client, "lender", "pass1234")
    login_user(client, "lender", "pass1234")

    client.post(
        "/lending/add_customer",
        data={"name": "Karthik", "phone": "9876500000"},
    )
    with app.app_context():
        cid = Customer.query.filter_by(name="Karthik").first().id

    client.post(
        "/lending/borrow",
        data={
            "customer_id": str(cid),
            "quantity": "2",
            "unit_price": "1500",
            "note": "Credit order",
        },
    )
    client.post(
        "/lending/payment",
        data={"customer_id": str(cid), "amount": "1200", "note": "UPI"},
    )

    with app.app_context():
        customer = db.session.get(Customer, cid)
        assert customer.total_borrowed == 3000.0
        assert customer.total_paid == 1200.0
        assert customer.remaining_balance == 1800.0


def test_restock_reminder_does_not_change_stock(app, client):
    """Adding a restock reminder records planning data without altering Product.quantity."""
    register_user(client, "planner", "pass1234")
    login_user(client, "planner", "pass1234")

    client.post(
        "/products/add",
        data={
            "name": "Chain Lube",
            "quantity": "2",
            "cost_price": "150",
            "selling_price": "250",
            "restock_threshold": "5",
        },
    )
    with app.app_context():
        pid = Product.query.filter_by(name="Chain Lube").first().id

    res = client.post(
        "/restock/add",
        data={
            "product_id": str(pid),
            "quantity_needed": "20",
            "purchase_price": "145",
            "supplier": "Moto Distributors",
            "note": "Order next week",
        },
        follow_redirects=True,
    )
    assert res.status_code == 200
    assert b"Stock unchanged" in res.data

    with app.app_context():
        product = db.session.get(Product, pid)
        reminder = RestockReminder.query.filter_by(product_id=pid).first()
        assert product.quantity == 2
        assert reminder is not None
        assert reminder.quantity_needed == 20
        assert reminder.total_cost == 2900.0


def test_barcode_scan_route(app, client):
    """Barcode lookup returns matching in-stock product JSON and handles missing/empty stock."""
    register_user(client, "scanner", "pass1234")
    login_user(client, "scanner", "pass1234")

    client.post(
        "/products/add",
        data={
            "name": "Spark Plug",
            "model": "SP-9",
            "category": "Spares",
            "quantity": "6",
            "cost_price": "90",
            "selling_price": "160",
            "restock_threshold": "2",
            "barcode": "SP9-001",
        },
    )
    client.post(
        "/products/add",
        data={
            "name": "Empty Item",
            "quantity": "0",
            "cost_price": "50",
            "selling_price": "80",
            "barcode": "EMPTY-001",
        },
    )

    hit = client.get("/scan-barcode/SP9-001").get_json()
    assert hit["found"] is True
    assert hit["name"] == "Spark Plug"
    assert hit["selling_price"] == 160.0

    out_of_stock = client.get("/scan-barcode/EMPTY-001").get_json()
    assert out_of_stock["found"] is False
    assert "out of stock" in out_of_stock["message"]

    miss = client.get("/scan-barcode/UNKNOWN-999").get_json()
    assert miss["found"] is False


def test_secret_key_persistence_and_env_override(tmp_path, monkeypatch):
    """SECRET_KEY is persisted on first run and overridden by INVENTPRO_SECRET_KEY."""
    monkeypatch.delenv("INVENTPRO_SECRET_KEY", raising=False)
    data_dir = str(tmp_path / "keys")
    os.makedirs(data_dir, exist_ok=True)

    first = get_secret_key(data_dir)
    second = get_secret_key(data_dir)
    assert first == second
    assert len(first) == 64

    monkeypatch.setenv("INVENTPRO_SECRET_KEY", "custom-override-key")
    assert get_secret_key(data_dir) == "custom-override-key"


def test_v1_schema_upgrade_on_startup(tmp_path):
    """Older v1 SQLite databases are upgraded cleanly without crashing."""
    data_dir = tmp_path / "legacy"
    data_dir.mkdir()
    db_file = data_dir / "inventory_system.db"

    conn = sqlite3.connect(db_file)
    conn.executescript(
        """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            username VARCHAR(80) NOT NULL UNIQUE,
            password_hash VARCHAR(256) NOT NULL,
            created_at DATETIME
        );
        CREATE TABLE products (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL,
            name VARCHAR(200) NOT NULL,
            model VARCHAR(200),
            category VARCHAR(100),
            quantity INTEGER,
            cost_price FLOAT,
            selling_price FLOAT,
            restock_threshold INTEGER,
            created_at DATETIME,
            updated_at DATETIME
        );
        CREATE TABLE bills (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL,
            bill_number VARCHAR(50) NOT NULL UNIQUE,
            customer_name VARCHAR(200),
            subtotal FLOAT,
            discount FLOAT,
            final_total FLOAT,
            profit FLOAT,
            bill_date DATETIME,
            created_at DATETIME
        );
        CREATE TABLE restock (
            id INTEGER PRIMARY KEY,
            product_id INTEGER,
            product_name VARCHAR(200),
            user_id INTEGER NOT NULL,
            quantity_added INTEGER,
            purchase_price FLOAT,
            total_cost FLOAT,
            supplier VARCHAR(200),
            note TEXT,
            restock_date DATETIME
        );
        INSERT INTO restock (id, product_id, product_name, user_id, quantity_added, purchase_price, total_cost)
        VALUES (1, NULL, 'Old Item', 1, 7, 100.0, 700.0);
        """
    )
    conn.commit()
    conn.close()

    upgraded_app = create_app(
        {
            "TESTING": True,
            "DATA_DIR": str(data_dir),
            "BACKUPS_DIR": str(data_dir / "backups"),
            "DB_PATH": str(db_file),
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{db_file}",
            "SECRET_KEY": "upgrade-test-key",
        }
    )

    with upgraded_app.app_context():
        inspector = db.inspect(db.engine)
        prod_cols = {col["name"] for col in inspector.get_columns("products")}
        bill_cols = {col["name"] for col in inspector.get_columns("bills")}
        tables = set(inspector.get_table_names())
        assert {"barcode", "expiry_date", "supplier_id", "extra_data"} <= prod_cols
        assert "customer_phone" in bill_cols
        assert "restock_reminders" in tables
        assert "restock" not in tables
        migrated = db.session.get(RestockReminder, 1)
        assert migrated is not None
        assert migrated.quantity_needed == 7
