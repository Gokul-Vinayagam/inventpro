"""InventPro — Offline-First Inventory & Billing POS entry point."""

from datetime import datetime
import logging
import os
import secrets
import shutil
import sqlite3
import sys
import threading
import webbrowser

from flask import Flask, flash, redirect, request, url_for
from flask_login import LoginManager, current_user, login_required
from sqlalchemy import event, text
from sqlalchemy.engine import Engine

from models import User, db

logging.basicConfig(level=logging.INFO)


def resource_path(relative_path: str) -> str:
    """Resolve bundled asset paths for both source runs and PyInstaller --onefile."""
    base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)


def get_data_dir() -> str:
    """Return a persistent per-user data directory outside temporary PyInstaller bundles."""
    env_dir = os.environ.get("INVENTPRO_DATA_DIR")
    if env_dir:
        data_dir = os.path.abspath(env_dir)
    elif os.name == "nt":
        appdata = os.environ.get("APPDATA") or os.path.expanduser("~")
        data_dir = os.path.join(appdata, "InventPro")
    else:
        data_dir = os.path.join(os.path.expanduser("~"), ".inventpro")
    os.makedirs(data_dir, exist_ok=True)
    return data_dir


def get_secret_key(data_dir: str) -> str:
    """Load SECRET_KEY from INVENTPRO_SECRET_KEY or persist a random key in data_dir."""
    env_key = os.environ.get("INVENTPRO_SECRET_KEY")
    if env_key:
        return env_key

    key_file = os.path.join(data_dir, ".secret_key")
    if os.path.exists(key_file):
        with open(key_file, "r", encoding="utf-8") as handle:
            existing = handle.read().strip()
        if existing:
            return existing

    generated = secrets.token_hex(32)
    with open(key_file, "w", encoding="utf-8") as handle:
        handle.write(generated)
    return generated


def _table_exists(conn, table_name: str) -> bool:
    row = conn.execute(
        text("SELECT 1 FROM sqlite_master WHERE type='table' AND name=:name"),
        {"name": table_name},
    ).fetchone()
    return row is not None


def _table_columns(conn, table_name: str) -> set[str]:
    rows = conn.execute(text(f'PRAGMA table_info("{table_name}")')).fetchall()
    return {row[1] for row in rows}


def upgrade_schema() -> None:
    """Apply lightweight, idempotent schema upgrades for older SQLite databases."""
    with db.engine.begin() as conn:
        if not _table_exists(conn, "restock_reminders"):
            for legacy_name in ("restock", "restocks"):
                if _table_exists(conn, legacy_name):
                    conn.execute(text(f'ALTER TABLE "{legacy_name}" RENAME TO "restock_reminders"'))
                    break

    db.create_all()

    with db.engine.begin() as conn:
        if _table_exists(conn, "products"):
            prod_cols = _table_columns(conn, "products")
            migrations = {
                "barcode": "ALTER TABLE products ADD COLUMN barcode VARCHAR(100)",
                "expiry_date": "ALTER TABLE products ADD COLUMN expiry_date DATE",
                "supplier_id": (
                    "ALTER TABLE products ADD COLUMN supplier_id INTEGER "
                    "REFERENCES suppliers(id) ON DELETE SET NULL"
                ),
                "extra_data": "ALTER TABLE products ADD COLUMN extra_data TEXT DEFAULT '{}'",
            }
            for col_name, ddl in migrations.items():
                if col_name not in prod_cols:
                    conn.execute(text(ddl))

        if _table_exists(conn, "bills"):
            bill_cols = _table_columns(conn, "bills")
            if "customer_phone" not in bill_cols:
                conn.execute(
                    text("ALTER TABLE bills ADD COLUMN customer_phone VARCHAR(30) DEFAULT ''")
                )

        if _table_exists(conn, "restock_reminders"):
            rr_cols = _table_columns(conn, "restock_reminders")
            if "quantity_needed" not in rr_cols:
                conn.execute(
                    text("ALTER TABLE restock_reminders ADD COLUMN quantity_needed INTEGER DEFAULT 0")
                )
                if "quantity_added" in rr_cols:
                    conn.execute(
                        text(
                            "UPDATE restock_reminders "
                            "SET quantity_needed = COALESCE(quantity_added, 0)"
                        )
                    )
            if "is_done" not in rr_cols:
                conn.execute(
                    text("ALTER TABLE restock_reminders ADD COLUMN is_done BOOLEAN DEFAULT 0")
                )
            if "created_at" not in rr_cols:
                conn.execute(
                    text("ALTER TABLE restock_reminders ADD COLUMN created_at DATETIME")
                )
                if "restock_date" in rr_cols:
                    conn.execute(
                        text("UPDATE restock_reminders SET created_at = restock_date")
                    )


@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    """Enforce SQLite foreign key constraints on every connection."""
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def create_app(test_config: dict | None = None) -> Flask:
    """Application factory configured for local/frozen runs or isolated tests."""
    data_dir = get_data_dir()
    if test_config and test_config.get("DATA_DIR"):
        data_dir = test_config["DATA_DIR"]
        os.makedirs(data_dir, exist_ok=True)

    backups_dir = os.path.join(data_dir, "backups")
    os.makedirs(backups_dir, exist_ok=True)
    db_path = os.path.join(data_dir, "inventory_system.db")

    flask_app = Flask(
        __name__,
        template_folder=resource_path("templates"),
        static_folder=resource_path("static"),
        instance_path=data_dir,
        instance_relative_config=True,
    )
    flask_app.config["DATA_DIR"] = data_dir
    flask_app.config["BACKUPS_DIR"] = backups_dir
    flask_app.config["DB_PATH"] = db_path
    flask_app.config["SECRET_KEY"] = (
        test_config.get("SECRET_KEY")
        if test_config and "SECRET_KEY" in test_config
        else get_secret_key(data_dir)
    )
    flask_app.config["SQLALCHEMY_DATABASE_URI"] = f"sqlite:///{db_path}"
    flask_app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    if test_config:
        flask_app.config.update(test_config)

    db.init_app(flask_app)

    login_manager = LoginManager()
    login_manager.init_app(flask_app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please login to continue."
    login_manager.login_message_category = "warning"

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    from routes.analytics import analytics_bp
    from routes.auth import auth_bp
    from routes.billing import billing_bp
    from routes.customer_history import customer_history_bp
    from routes.dashboard import dashboard_bp
    from routes.expiry import expiry_bp
    from routes.lending import lending_bp
    from routes.products import products_bp
    from routes.restock_reminder import restock_reminder_bp
    from routes.supplier import supplier_bp

    flask_app.register_blueprint(auth_bp)
    flask_app.register_blueprint(dashboard_bp)
    flask_app.register_blueprint(products_bp)
    flask_app.register_blueprint(billing_bp)
    flask_app.register_blueprint(analytics_bp)
    flask_app.register_blueprint(lending_bp)
    flask_app.register_blueprint(restock_reminder_bp)
    flask_app.register_blueprint(expiry_bp)
    flask_app.register_blueprint(supplier_bp)
    flask_app.register_blueprint(customer_history_bp)

    @flask_app.route("/")
    def index():
        if current_user.is_authenticated:
            return redirect(url_for("dashboard.index"))
        return redirect(url_for("auth.login"))

    @flask_app.route("/backup")
    @login_required
    def backup():
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = os.path.join(
            flask_app.config["BACKUPS_DIR"],
            f"inventpro_backup_{ts}.db",
        )
        shutil.copy2(flask_app.config["DB_PATH"], backup_path)
        flash(f"Backup created: inventpro_backup_{ts}.db", "success")
        return redirect(url_for("dashboard.index"))

    @flask_app.route("/restore", methods=["POST"])
    @login_required
    def restore():
        if "backup_file" not in request.files:
            flash("No file selected.", "danger")
            return redirect(url_for("dashboard.index"))
        file = request.files["backup_file"]
        if not file.filename.endswith(".db"):
            flash("Invalid file. Upload a .db backup file.", "danger")
            return redirect(url_for("dashboard.index"))

        header = file.stream.read(16)
        file.stream.seek(0)
        if header != b"SQLite format 3\x00":
            flash("Invalid SQLite database file.", "danger")
            return redirect(url_for("dashboard.index"))

        db.session.remove()
        db.engine.dispose()
        file.save(flask_app.config["DB_PATH"])
        with flask_app.app_context():
            upgrade_schema()
        flash("Database restored! Please restart the app.", "success")
        return redirect(url_for("dashboard.index"))

    @flask_app.context_processor
    def inject_globals():
        return {"now": datetime.utcnow()}

    with flask_app.app_context():
        upgrade_schema()

    return flask_app


app = None if os.environ.get("INVENTPRO_SKIP_AUTO_APP") == "1" else create_app()


def open_browser(url: str) -> None:
    """Open the default browser to the local InventPro server."""
    webbrowser.open(url)


if __name__ == "__main__":
    if app is None:
        app = create_app()
    host = os.environ.get("INVENTPRO_HOST", "127.0.0.1")
    port = int(os.environ.get("INVENTPRO_PORT", "5000"))
    url = f"http://{host}:{port}"

    print("\n" + "=" * 52)
    print("   InventPro — Inventory Management System")
    print(f"   Running at: {url}")
    print(f"   Data dir:   {app.config['DATA_DIR']}")
    print("=" * 52 + "\n")

    if os.environ.get("INVENTPRO_NO_BROWSER") != "1":
        threading.Timer(1.5, open_browser, args=(url,)).start()
    app.run(debug=False, port=port, host=host)
