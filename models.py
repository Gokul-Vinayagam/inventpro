"""SQLAlchemy database models for InventPro."""

from datetime import datetime
import json

from flask_login import UserMixin
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()


class User(UserMixin, db.Model):
    """Local application user account with per-user isolated data."""

    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    products = db.relationship("Product", backref="owner", lazy=True, cascade="all, delete-orphan")
    bills = db.relationship("Bill", backref="owner", lazy=True, cascade="all, delete-orphan")
    customers = db.relationship("Customer", backref="owner", lazy=True, cascade="all, delete-orphan")

    def set_password(self, password: str) -> None:
        """Hash and store the user's password using Werkzeug."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Verify a plaintext password against the stored hash."""
        return check_password_hash(self.password_hash, password)


class ProductColumn(db.Model):
    """Dynamic user-defined extra columns for products."""

    __tablename__ = "product_columns"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    col_key = db.Column(db.String(80), nullable=False)
    col_label = db.Column(db.String(120), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Supplier(db.Model):
    """Supplier records linked optionally to inventory products."""

    __tablename__ = "suppliers"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, nullable=False)
    name = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(30))
    email = db.Column(db.String(200))
    address = db.Column(db.Text)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    products = db.relationship(
        "Product",
        backref="supplier",
        lazy=True,
        foreign_keys="Product.supplier_id",
        passive_deletes=True,
    )


class Product(db.Model):
    """Inventory product with pricing, barcode, expiry, supplier, and custom JSON fields."""

    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    model = db.Column(db.String(200))
    category = db.Column(db.String(100))
    quantity = db.Column(db.Integer, default=0)
    cost_price = db.Column(db.Float, default=0.0)
    selling_price = db.Column(db.Float, default=0.0)
    restock_threshold = db.Column(db.Integer, default=5)
    barcode = db.Column(db.String(100))
    expiry_date = db.Column(db.Date, nullable=True)
    supplier_id = db.Column(
        db.Integer,
        db.ForeignKey("suppliers.id", ondelete="SET NULL"),
        nullable=True,
    )
    extra_data = db.Column(db.Text, default="{}")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    bill_items = db.relationship(
        "BillItem",
        backref="product",
        lazy=True,
        foreign_keys="BillItem.product_id",
        passive_deletes=True,
    )
    restock_entries = db.relationship(
        "RestockReminder",
        backref="product",
        lazy=True,
        passive_deletes=True,
    )
    borrow_items = db.relationship(
        "BorrowTransaction",
        backref="product",
        lazy=True,
        passive_deletes=True,
    )

    def get_extra(self) -> dict:
        """Return parsed custom column values as a dictionary."""
        try:
            return json.loads(self.extra_data or "{}")
        except (ValueError, TypeError):
            return {}

    def set_extra(self, data: dict) -> None:
        """Serialize custom column values to JSON."""
        self.extra_data = json.dumps(data)


class Bill(db.Model):
    """POS sales invoice header."""

    __tablename__ = "bills"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    bill_number = db.Column(db.String(50), unique=True, nullable=False)
    customer_name = db.Column(db.String(200), default="Walk-in Customer")
    customer_phone = db.Column(db.String(30), default="")
    subtotal = db.Column(db.Float, default=0.0)
    discount = db.Column(db.Float, default=0.0)
    final_total = db.Column(db.Float, default=0.0)
    profit = db.Column(db.Float, default=0.0)
    bill_date = db.Column(db.DateTime, default=datetime.utcnow)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    items = db.relationship("BillItem", backref="bill", lazy=True, cascade="all, delete-orphan")


class BillItem(db.Model):
    """Individual line item belonging to a Bill."""

    __tablename__ = "bill_items"

    id = db.Column(db.Integer, primary_key=True)
    bill_id = db.Column(db.Integer, db.ForeignKey("bills.id"), nullable=False)
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
    )
    user_id = db.Column(db.Integer, nullable=False)
    product_name = db.Column(db.String(200))
    quantity = db.Column(db.Integer, default=1)
    unit_price = db.Column(db.Float, default=0.0)
    cost_price = db.Column(db.Float, default=0.0)
    total_price = db.Column(db.Float, default=0.0)
    profit = db.Column(db.Float, default=0.0)


class Customer(db.Model):
    """Credit/lending customer ledger."""

    __tablename__ = "customers"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    name = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(20))
    email = db.Column(db.String(200))
    address = db.Column(db.Text)
    total_borrowed = db.Column(db.Float, default=0.0)
    total_paid = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    borrow_transactions = db.relationship(
        "BorrowTransaction",
        backref="customer",
        lazy=True,
        cascade="all, delete-orphan",
    )
    payments = db.relationship(
        "Payment",
        backref="customer",
        lazy=True,
        cascade="all, delete-orphan",
    )

    @property
    def remaining_balance(self) -> float:
        """Live balance owed by the customer."""
        return round(self.total_borrowed - self.total_paid, 2)


class BorrowTransaction(db.Model):
    """Item or cash credit entry recorded against a lending customer."""

    __tablename__ = "borrow_transactions"

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"), nullable=False)
    user_id = db.Column(db.Integer, nullable=False)
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
    )
    product_name = db.Column(db.String(200))
    quantity = db.Column(db.Integer, default=1)
    unit_price = db.Column(db.Float, default=0.0)
    total_amount = db.Column(db.Float, default=0.0)
    note = db.Column(db.Text)
    transaction_date = db.Column(db.DateTime, default=datetime.utcnow)


class Payment(db.Model):
    """Repayment entry recorded against a lending customer."""

    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"), nullable=False)
    user_id = db.Column(db.Integer, nullable=False)
    amount = db.Column(db.Float, default=0.0)
    note = db.Column(db.Text)
    payment_date = db.Column(db.DateTime, default=datetime.utcnow)


class RestockReminder(db.Model):
    """Planning-only restock reminder; creating reminders does NOT alter stock."""

    __tablename__ = "restock_reminders"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,
    )
    product_name = db.Column(db.String(200))
    user_id = db.Column(db.Integer, nullable=False)
    quantity_needed = db.Column(db.Integer, default=0)
    purchase_price = db.Column(db.Float, default=0.0)
    total_cost = db.Column(db.Float, default=0.0)
    supplier = db.Column(db.String(200))
    note = db.Column(db.Text)
    is_done = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
