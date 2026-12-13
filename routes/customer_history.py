"""FEATURE 5: Customer History from Billing — read from bills, no billing logic changed."""
from flask import Blueprint, flash, redirect, render_template, url_for
from flask_login import current_user, login_required
from sqlalchemy import func

from models import Bill, db

customer_history_bp = Blueprint('customer_history', __name__)

@customer_history_bp.route('/customer-history')
@login_required
def index():
    # Group bills by phone number (non-empty), show unique customers
    customers = db.session.query(
        Bill.customer_name,
        Bill.customer_phone,
        func.count(Bill.id).label('bill_count'),
        func.sum(Bill.final_total).label('total_spent'),
        func.max(Bill.bill_date).label('last_visit'),
    ).filter(
        Bill.user_id == current_user.id,
        Bill.customer_phone != '',
        Bill.customer_phone.isnot(None),
    ).group_by(Bill.customer_phone).order_by(func.max(Bill.bill_date).desc()).all()
    return render_template('customer_history/index.html', customers=customers)

@customer_history_bp.route('/customer-history/<phone>')
@login_required
def detail(phone):
    bills = Bill.query.filter_by(user_id=current_user.id, customer_phone=phone)\
                .order_by(Bill.bill_date.desc()).all()
    if not bills:
        flash('No records found for this customer.', 'warning')
        return redirect(url_for('customer_history.index'))
    customer_name = bills[0].customer_name
    total_spent   = sum(b.final_total for b in bills)
    return render_template('customer_history/detail.html',
                           bills=bills, phone=phone,
                           customer_name=customer_name, total_spent=total_spent)

@customer_history_bp.route('/customer-history/delete/<phone>', methods=['POST'])
@login_required
def delete_customer(phone):
    bills = Bill.query.filter_by(user_id=current_user.id, customer_phone=phone).all()
    for b in bills:
        b.customer_phone = ''
    db.session.commit()
    flash('Customer history cleared.', 'warning')
    return redirect(url_for('customer_history.index'))
