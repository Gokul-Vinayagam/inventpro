"""FEATURE 3: Expiry Alerts — read-only, no inventory change."""
from datetime import date, timedelta

from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required

from models import Product, db

expiry_bp = Blueprint('expiry', __name__)

@expiry_bp.route('/expiry')
@login_required
def index():
    today    = date.today()
    in5      = today + timedelta(days=5)
    in10     = today + timedelta(days=10)
    exp_5    = Product.query.filter(
        Product.user_id == current_user.id,
        Product.expiry_date.isnot(None),
        Product.expiry_date <= in5,
        Product.expiry_date >= today,
    ).order_by(Product.expiry_date).all()
    exp_10   = Product.query.filter(
        Product.user_id == current_user.id,
        Product.expiry_date.isnot(None),
        Product.expiry_date > in5,
        Product.expiry_date <= in10,
    ).order_by(Product.expiry_date).all()
    expired  = Product.query.filter(
        Product.user_id == current_user.id,
        Product.expiry_date.isnot(None),
        Product.expiry_date < today,
    ).order_by(Product.expiry_date.desc()).all()
    return render_template('expiry/index.html',
                           exp_5=exp_5, exp_10=exp_10, expired=expired, today=today)

@expiry_bp.route('/expiry/delete/<int:product_id>', methods=['POST'])
@login_required
def delete_product(product_id):
    from models import BillItem, RestockReminder, BorrowTransaction
    product = Product.query.filter_by(id=product_id, user_id=current_user.id).first_or_404()
    name = product.name
    BillItem.query.filter_by(product_id=product_id, user_id=current_user.id).update({'product_id': None})
    RestockReminder.query.filter_by(product_id=product_id, user_id=current_user.id).update({'product_id': None})
    BorrowTransaction.query.filter_by(product_id=product_id, user_id=current_user.id).update({'product_id': None})
    db.session.commit()
    db.session.delete(product)
    db.session.commit()
    flash(f'Product "{name}" deleted from expiry list.', 'warning')
    return redirect(url_for('expiry.index'))
