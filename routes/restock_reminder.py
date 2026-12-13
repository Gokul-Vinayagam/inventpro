"""FEATURE 8: Restock Reminder — does NOT change stock quantity."""
from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import db, Product, RestockReminder

restock_reminder_bp = Blueprint('restock', __name__)

@restock_reminder_bp.route('/restock')
@login_required
def index():
    products  = Product.query.filter_by(user_id=current_user.id).order_by(Product.name).all()
    low_stock = [p for p in products if p.quantity <= p.restock_threshold]
    reminders = RestockReminder.query.filter_by(user_id=current_user.id)\
                    .order_by(RestockReminder.created_at.desc()).limit(100).all()
    return render_template('restock_reminder/index.html',
                           products=products, low_stock=low_stock, reminders=reminders)

@restock_reminder_bp.route('/restock/add', methods=['POST'])
@login_required
def add():
    product_id     = int(request.form.get('product_id'))
    product        = Product.query.filter_by(id=product_id, user_id=current_user.id).first_or_404()
    quantity       = int(request.form.get('quantity_needed', 0) or 0)
    purchase_price = float(request.form.get('purchase_price', 0) or 0)
    supplier       = request.form.get('supplier', '').strip()
    note           = request.form.get('note', '').strip()
    if quantity <= 0:
        flash('Quantity must be > 0.', 'danger')
        return redirect(url_for('restock.index'))
    entry = RestockReminder(
        product_id=product_id, product_name=product.name,
        user_id=current_user.id, quantity_needed=quantity,
        purchase_price=purchase_price,
        total_cost=quantity * purchase_price,
        supplier=supplier, note=note,
    )
    # Stock is NOT changed — reminder only
    db.session.add(entry)
    db.session.commit()
    flash(f'Restock reminder added for "{product.name}". Stock unchanged.', 'success')
    return redirect(url_for('restock.index'))

@restock_reminder_bp.route('/restock/done/<int:entry_id>', methods=['POST'])
@login_required
def mark_done(entry_id):
    entry = RestockReminder.query.filter_by(id=entry_id, user_id=current_user.id).first_or_404()
    entry.is_done = not entry.is_done
    db.session.commit()
    flash('Reminder updated.', 'success')
    return redirect(url_for('restock.index'))

@restock_reminder_bp.route('/restock/delete/<int:entry_id>', methods=['POST'])
@login_required
def delete_entry(entry_id):
    entry = RestockReminder.query.filter_by(id=entry_id, user_id=current_user.id).first_or_404()
    db.session.delete(entry)
    db.session.commit()
    flash('Reminder deleted.', 'warning')
    return redirect(url_for('restock.index'))
