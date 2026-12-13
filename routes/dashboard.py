from datetime import date

from flask import Blueprint, render_template
from flask_login import current_user, login_required
from sqlalchemy import func

from models import Bill, BillItem, Customer, Product, db

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/dashboard')
@login_required
def index():
    uid = current_user.id
    today = date.today()

    total_products = Product.query.filter_by(user_id=uid).count()
    low_stock = Product.query.filter(
        Product.user_id == uid,
        Product.quantity <= Product.restock_threshold
    ).all()
    low_stock_count = len(low_stock)

    today_bills = Bill.query.filter(
        Bill.user_id == uid,
        func.date(Bill.bill_date) == today
    ).all()
    today_sales = sum(b.final_total for b in today_bills)
    today_profit = sum(b.profit for b in today_bills)

    month_bills = Bill.query.filter(
        Bill.user_id == uid,
        func.strftime('%Y-%m', Bill.bill_date) == today.strftime('%Y-%m')
    ).all()
    monthly_sales = sum(b.final_total for b in month_bills)

    # Most selling product this month
    most_selling = db.session.query(
        BillItem.product_name,
        func.sum(BillItem.quantity).label('total_qty')
    ).filter(
        BillItem.user_id == uid,
        BillItem.bill_id.in_([b.id for b in month_bills])
    ).group_by(BillItem.product_name).order_by(func.sum(BillItem.quantity).desc()).first()

    pending_customers = Customer.query.filter(
        Customer.user_id == uid,
        Customer.total_borrowed > Customer.total_paid
    ).order_by((Customer.total_borrowed - Customer.total_paid).desc()).limit(5).all()

    recent_bills = Bill.query.filter_by(user_id=uid).order_by(Bill.bill_date.desc()).limit(5).all()

    return render_template('dashboard.html',
        total_products=total_products,
        low_stock_count=low_stock_count,
        low_stock_items=low_stock[:5],
        today_sales=today_sales,
        today_profit=today_profit,
        monthly_sales=monthly_sales,
        most_selling=most_selling,
        pending_customers=pending_customers,
        recent_bills=recent_bills
    )
