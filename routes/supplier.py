"""FEATURE 4: Supplier Management."""
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import db, Supplier, Product

supplier_bp = Blueprint('supplier', __name__)

@supplier_bp.route('/suppliers')
@login_required
def index():
    suppliers = Supplier.query.filter_by(user_id=current_user.id).order_by(Supplier.name).all()
    return render_template('supplier/index.html', suppliers=suppliers)

@supplier_bp.route('/suppliers/add', methods=['POST'])
@login_required
def add():
    name = request.form.get('name', '').strip()
    if not name:
        flash('Supplier name required.', 'danger')
        return redirect(url_for('supplier.index'))
    db.session.add(Supplier(
        user_id=current_user.id, name=name,
        phone=request.form.get('phone','').strip(),
        email=request.form.get('email','').strip(),
        address=request.form.get('address','').strip(),
        notes=request.form.get('notes','').strip(),
    ))
    db.session.commit()
    flash(f'Supplier "{name}" added!', 'success')
    return redirect(url_for('supplier.index'))

@supplier_bp.route('/suppliers/edit/<int:sid>', methods=['GET', 'POST'])
@login_required
def edit(sid):
    s = Supplier.query.filter_by(id=sid, user_id=current_user.id).first_or_404()
    if request.method == 'POST':
        s.name    = request.form.get('name', s.name).strip()
        s.phone   = request.form.get('phone', '').strip()
        s.email   = request.form.get('email', '').strip()
        s.address = request.form.get('address', '').strip()
        s.notes   = request.form.get('notes', '').strip()
        db.session.commit()
        flash('Supplier updated!', 'success')
        return redirect(url_for('supplier.index'))
    return render_template('supplier/edit.html', supplier=s)

@supplier_bp.route('/suppliers/delete/<int:sid>', methods=['POST'])
@login_required
def delete(sid):
    s = Supplier.query.filter_by(id=sid, user_id=current_user.id).first_or_404()
    Product.query.filter_by(supplier_id=sid, user_id=current_user.id).update({'supplier_id': None})
    db.session.commit()
    db.session.delete(s)
    db.session.commit()
    flash('Supplier deleted.', 'warning')
    return redirect(url_for('supplier.index'))
