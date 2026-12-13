from datetime import datetime
import json

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
import pandas as pd

from models import BillItem, BorrowTransaction, Product, ProductColumn, RestockReminder, Supplier, db

products_bp = Blueprint('products', __name__)

# ── helpers ────────────────────────────────────────────────────────────────
def get_user_columns():
    return ProductColumn.query.filter_by(user_id=current_user.id).order_by(ProductColumn.id).all()

# ── list ───────────────────────────────────────────────────────────────────
@products_bp.route('/products')
@login_required
def index():
    search   = request.args.get('search', '')
    category = request.args.get('category', '')
    query    = Product.query.filter_by(user_id=current_user.id)
    if search:
        query = query.filter(Product.name.ilike(f'%{search}%'))
    if category:
        query = query.filter_by(category=category)
    products   = query.order_by(Product.name).all()
    categories = db.session.query(Product.category).filter_by(user_id=current_user.id).distinct().all()
    categories = [c[0] for c in categories if c[0]]
    columns    = get_user_columns()
    return render_template('products/index.html', products=products, categories=categories,
                           search=search, selected_category=category, columns=columns)

# ── add ────────────────────────────────────────────────────────────────────
@products_bp.route('/products/add', methods=['GET', 'POST'])
@login_required
def add():
    columns   = get_user_columns()
    suppliers = Supplier.query.filter_by(user_id=current_user.id).order_by(Supplier.name).all()
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        if not name:
            flash('Product name is required.', 'danger')
            return render_template('products/add.html', columns=columns, suppliers=suppliers)
        exp_str = request.form.get('expiry_date', '').strip()
        exp_date = datetime.strptime(exp_str, '%Y-%m-%d').date() if exp_str else None
        raw_sup_id = request.form.get('supplier_id') or None
        sup_id = None
        if raw_sup_id:
            supplier = Supplier.query.filter_by(id=int(raw_sup_id), user_id=current_user.id).first()
            sup_id = supplier.id if supplier else None
        extra = {}
        for col in columns:
            val = request.form.get(f'extra_{col.col_key}', '').strip()
            extra[col.col_key] = val
        product = Product(
            user_id=current_user.id,
            name=name,
            model=request.form.get('model', '').strip(),
            category=request.form.get('category', '').strip(),
            quantity=int(request.form.get('quantity', 0) or 0),
            cost_price=float(request.form.get('cost_price', 0) or 0),
            selling_price=float(request.form.get('selling_price', 0) or 0),
            restock_threshold=int(request.form.get('restock_threshold', 5) or 5),
            barcode=request.form.get('barcode', '').strip(),
            expiry_date=exp_date,
            supplier_id=sup_id,
            extra_data=json.dumps(extra),
        )
        db.session.add(product)
        db.session.commit()
        flash(f'Product "{name}" added!', 'success')
        return redirect(url_for('products.index'))
    return render_template('products/add.html', columns=columns, suppliers=suppliers)

# ── edit ───────────────────────────────────────────────────────────────────
@products_bp.route('/products/edit/<int:product_id>', methods=['GET', 'POST'])
@login_required
def edit(product_id):
    product   = Product.query.filter_by(id=product_id, user_id=current_user.id).first_or_404()
    columns   = get_user_columns()
    suppliers = Supplier.query.filter_by(user_id=current_user.id).order_by(Supplier.name).all()
    if request.method == 'POST':
        exp_str = request.form.get('expiry_date', '').strip()
        raw_sup_id = request.form.get('supplier_id') or None
        sup_id = None
        if raw_sup_id:
            supplier = Supplier.query.filter_by(id=int(raw_sup_id), user_id=current_user.id).first()
            sup_id = supplier.id if supplier else None
        extra = product.get_extra()
        for col in columns:
            extra[col.col_key] = request.form.get(f'extra_{col.col_key}', '').strip()
        product.name              = request.form.get('name', '').strip()
        product.model             = request.form.get('model', '').strip()
        product.category          = request.form.get('category', '').strip()
        product.quantity          = int(request.form.get('quantity', 0) or 0)
        product.cost_price        = float(request.form.get('cost_price', 0) or 0)
        product.selling_price     = float(request.form.get('selling_price', 0) or 0)
        product.restock_threshold = int(request.form.get('restock_threshold', 5) or 5)
        product.barcode           = request.form.get('barcode', '').strip()
        product.expiry_date       = datetime.strptime(exp_str, '%Y-%m-%d').date() if exp_str else None
        product.supplier_id       = sup_id
        product.extra_data        = json.dumps(extra)
        product.updated_at        = datetime.utcnow()
        db.session.commit()
        flash(f'Product "{product.name}" updated!', 'success')
        return redirect(url_for('products.index'))
    return render_template('products/edit.html', product=product, columns=columns, suppliers=suppliers)

# ── delete ─────────────────────────────────────────────────────────────────
@products_bp.route('/products/delete/<int:product_id>', methods=['POST'])
@login_required
def delete(product_id):
    product = Product.query.filter_by(id=product_id, user_id=current_user.id).first_or_404()
    name = product.name
    BillItem.query.filter_by(product_id=product_id, user_id=current_user.id).update({'product_id': None})
    RestockReminder.query.filter_by(product_id=product_id, user_id=current_user.id).update({'product_id': None})
    BorrowTransaction.query.filter_by(product_id=product_id, user_id=current_user.id).update({'product_id': None})
    db.session.commit()
    db.session.delete(product)
    db.session.commit()
    flash(f'Product "{name}" deleted.', 'warning')
    return redirect(url_for('products.index'))

# ── barcode scan ────────────────────────────────────────────────────────────
@products_bp.route('/scan-barcode/<barcode>')
@login_required
def scan_barcode(barcode):
    product = Product.query.filter_by(barcode=barcode.strip(), user_id=current_user.id).first()
    if not product:
        return jsonify({'found': False, 'message': f'No product with barcode: {barcode}'})
    if product.quantity <= 0:
        return jsonify({'found': False, 'message': f'"{product.name}" is out of stock.'})
    return jsonify({
        'found': True,
        'id': product.id, 'name': product.name,
        'model': product.model or '', 'category': product.category or '',
        'quantity': product.quantity, 'selling_price': product.selling_price,
        'cost_price': product.cost_price,
    })

# ── dynamic columns manage ─────────────────────────────────────────────────
@products_bp.route('/products/columns', methods=['GET', 'POST'])
@login_required
def manage_columns():
    if request.method == 'POST':
        action = request.form.get('action')
        if action == 'add':
            label = request.form.get('col_label', '').strip()
            if label:
                key = label.lower().replace(' ', '_')[:40]
                exists = ProductColumn.query.filter_by(user_id=current_user.id, col_key=key).first()
                if not exists:
                    db.session.add(ProductColumn(user_id=current_user.id, col_key=key, col_label=label))
                    db.session.commit()
                    flash(f'Column "{label}" added!', 'success')
                else:
                    flash('Column already exists.', 'warning')
        elif action == 'rename':
            col_id = int(request.form.get('col_id'))
            col    = ProductColumn.query.filter_by(id=col_id, user_id=current_user.id).first()
            if col:
                col.col_label = request.form.get('new_label', col.col_label).strip()
                db.session.commit()
                flash('Column renamed!', 'success')
        elif action == 'delete':
            col_id = int(request.form.get('col_id'))
            col    = ProductColumn.query.filter_by(id=col_id, user_id=current_user.id).first()
            if col:
                db.session.delete(col)
                db.session.commit()
                flash('Column deleted.', 'warning')
        return redirect(url_for('products.manage_columns'))
    columns = get_user_columns()
    return render_template('products/columns.html', columns=columns)

# ── excel import ────────────────────────────────────────────────────────────
@products_bp.route('/products/import', methods=['GET', 'POST'])
@login_required
def import_excel():
    if request.method == 'POST':
        if 'excel_file' not in request.files:
            flash('No file uploaded.', 'danger')
            return redirect(url_for('products.import_excel'))
        file = request.files['excel_file']
        if not (file.filename.endswith('.xlsx') or file.filename.endswith('.xls')):
            flash('Please upload an Excel file (.xlsx or .xls).', 'danger')
            return redirect(url_for('products.import_excel'))
        try:
            df = pd.read_excel(file)
            df.columns = [c.lower().strip().replace(' ', '_') for c in df.columns]
            columns    = get_user_columns()
            count = 0
            for _, row in df.iterrows():
                pname_raw = row.get('name', row.get('product_name', ''))
                pname = '' if pd.isna(pname_raw) else str(pname_raw).strip()
                if not pname:
                    continue
                exp_date = None
                if 'expiry_date' in df.columns and not pd.isna(row.get('expiry_date')):
                    try:
                        exp_date = pd.to_datetime(row['expiry_date']).date()
                    except Exception:
                        exp_date = None
                extra = {}
                for col in columns:
                    key_variants = [col.col_key, col.col_label.lower().replace(' ', '_')]
                    for kv in key_variants:
                        if kv in df.columns and not pd.isna(row.get(kv)):
                            extra[col.col_key] = str(row[kv]).strip()
                            break

                def _cell_str(key):
                    val = row.get(key, '')
                    return '' if pd.isna(val) else str(val).strip()

                def _cell_int(key, default=0):
                    val = row.get(key, default)
                    return default if pd.isna(val) else int(val)

                def _cell_float(key, default=0.0):
                    val = row.get(key, default)
                    return default if pd.isna(val) else float(val)

                p = Product(
                    user_id=current_user.id,
                    name=pname,
                    model=_cell_str('model'),
                    category=_cell_str('category'),
                    quantity=_cell_int('quantity', 0),
                    cost_price=_cell_float('cost_price', 0.0),
                    selling_price=_cell_float('selling_price', 0.0),
                    restock_threshold=_cell_int('restock_threshold', 5),
                    barcode=_cell_str('barcode'),
                    expiry_date=exp_date,
                    extra_data=json.dumps(extra),
                )
                db.session.add(p)
                count += 1
            db.session.commit()
            flash(f'Imported {count} products!', 'success')
            return redirect(url_for('products.index'))
        except Exception as e:
            db.session.rollback()
            flash(f'Error: {str(e)}', 'danger')
    return render_template('products/import.html')

# ── search (used by billing AJAX) ───────────────────────────────────────────
@products_bp.route('/products/search-json')
@login_required
def search_json():
    q = request.args.get('q', '').strip()
    products = Product.query.filter(
        Product.user_id == current_user.id,
        Product.quantity > 0,
        Product.name.ilike(f'%{q}%') if q else Product.name.isnot(None),
    ).order_by(Product.name).limit(20).all()
    return jsonify([{
        'id': p.id, 'name': p.name, 'model': p.model or '',
        'category': p.category or '', 'quantity': p.quantity,
        'selling_price': p.selling_price, 'cost_price': p.cost_price,
        'barcode': p.barcode or '',
    } for p in products])
