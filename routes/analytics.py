"""FEATURE 9: Analytics with Daily Profit Dashboard + Monthly Revenue Graph."""
from datetime import date, timedelta

from flask import Blueprint, jsonify, render_template
from flask_login import current_user, login_required
from sqlalchemy import func

from models import Bill, BillItem, Customer, Product, db

analytics_bp = Blueprint('analytics', __name__)

@analytics_bp.route('/analytics')
@login_required
def index():
    return render_template('analytics/index.html')

@analytics_bp.route('/analytics/data')
@login_required
def data():
    uid   = current_user.id
    today = date.today()

    # Daily sales last 30 days
    daily = []
    for i in range(29, -1, -1):
        d     = today - timedelta(days=i)
        bills = Bill.query.filter(Bill.user_id == uid, func.date(Bill.bill_date) == d).all()
        daily.append({'date': d.strftime('%d %b'),
                      'sales': round(sum(b.final_total for b in bills), 2),
                      'profit': round(sum(b.profit for b in bills), 2)})

    # Monthly revenue last 12 months
    monthly = []
    for i in range(11, -1, -1):
        m     = today.replace(day=1) - timedelta(days=i*30)
        mstr  = m.strftime('%Y-%m')
        bills = Bill.query.filter(Bill.user_id == uid,
                    func.strftime('%Y-%m', Bill.bill_date) == mstr).all()
        monthly.append({'month': m.strftime('%b %Y'),
                        'revenue': round(sum(b.final_total for b in bills), 2),
                        'profit':  round(sum(b.profit for b in bills), 2)})

    # Top products last 30 days
    ids30 = [b.id for b in Bill.query.filter(
        Bill.user_id == uid, Bill.bill_date >= today - timedelta(days=30)).all()]
    top = db.session.query(
        BillItem.product_name,
        func.sum(BillItem.quantity).label('qty'),
        func.sum(BillItem.total_price).label('rev'),
    ).filter(BillItem.user_id == uid, BillItem.bill_id.in_(ids30))\
     .group_by(BillItem.product_name)\
     .order_by(func.sum(BillItem.quantity).desc()).limit(10).all()

    # Category pie
    cats = db.session.query(
        Product.category, func.sum(BillItem.total_price).label('total')
    ).join(Product, BillItem.product_id == Product.id)\
     .filter(BillItem.user_id == uid, BillItem.bill_id.in_(ids30))\
     .group_by(Product.category).all()

    return jsonify({
        'daily': daily, 'monthly': monthly,
        'top_products': [{'name': r.product_name, 'qty': int(r.qty),
                          'revenue': round(float(r.rev), 2)} for r in top],
        'categories': [{'name': r.category or 'Uncategorized',
                        'value': round(float(r.total), 2)} for r in cats],
    })

@analytics_bp.route('/analytics/daily-profit')
@login_required
def daily_profit():
    uid   = current_user.id
    today = date.today()

    today_bills = Bill.query.filter(
        Bill.user_id == uid, func.date(Bill.bill_date) == today).all()
    today_sales  = round(sum(b.final_total for b in today_bills), 2)
    today_profit = round(sum(b.profit for b in today_bills), 2)

    # Pending lending
    customers = Customer.query.filter_by(user_id=uid).all()
    pending_amt  = round(sum(c.remaining_balance for c in customers if c.remaining_balance > 0), 2)

    # Low stock count
    low_stock = Product.query.filter(
        Product.user_id == uid, Product.quantity <= Product.restock_threshold).count()

    # Top selling today
    ids_today = [b.id for b in today_bills]
    top_today = None
    if ids_today:
        row = db.session.query(
            BillItem.product_name, func.sum(BillItem.quantity).label('qty')
        ).filter(BillItem.user_id == uid, BillItem.bill_id.in_(ids_today))\
         .group_by(BillItem.product_name)\
         .order_by(func.sum(BillItem.quantity).desc()).first()
        if row:
            top_today = row.product_name

    return jsonify({
        'today_sales': today_sales, 'today_profit': today_profit,
        'pending_lending': pending_amt, 'low_stock_count': low_stock,
        'top_today': top_today or '—',
    })
