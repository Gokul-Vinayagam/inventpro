from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from models import db, Customer, BorrowTransaction, Payment, Product

lending_bp = Blueprint('lending', __name__)


@lending_bp.route('/lending')
@login_required
def index():
    customers = Customer.query.filter_by(user_id=current_user.id).order_by(Customer.name).all()
    return render_template('lending/index.html', customers=customers)


@lending_bp.route('/lending/add_customer', methods=['POST'])
@login_required
def add_customer():
    name = request.form.get('name', '').strip()
    if not name:
        flash('Customer name is required.', 'danger')
        return redirect(url_for('lending.index'))
    customer = Customer(
        user_id=current_user.id,
        name=name,
        phone=request.form.get('phone', '').strip(),
        email=request.form.get('email', '').strip(),
        address=request.form.get('address', '').strip(),
    )
    db.session.add(customer)
    db.session.commit()
    flash(f'Customer "{name}" added!', 'success')
    return redirect(url_for('lending.index'))


@lending_bp.route('/lending/customer/<int:customer_id>')
@login_required
def customer_detail(customer_id):
    customer     = Customer.query.filter_by(id=customer_id, user_id=current_user.id).first_or_404()
    products     = Product.query.filter(Product.user_id == current_user.id, Product.quantity > 0).all()
    transactions = BorrowTransaction.query.filter_by(customer_id=customer_id, user_id=current_user.id)\
                        .order_by(BorrowTransaction.transaction_date.desc()).all()
    payments     = Payment.query.filter_by(customer_id=customer_id, user_id=current_user.id)\
                        .order_by(Payment.payment_date.desc()).all()
    return render_template('lending/customer.html',
                           customer=customer, products=products,
                           transactions=transactions, payments=payments)


@lending_bp.route('/lending/borrow', methods=['POST'])
@login_required
def borrow():
    customer_id  = int(request.form.get('customer_id'))
    customer     = Customer.query.filter_by(id=customer_id, user_id=current_user.id).first_or_404()
    product_id   = request.form.get('product_id')
    quantity     = int(request.form.get('quantity', 1) or 1)
    unit_price   = float(request.form.get('unit_price', 0) or 0)
    note         = request.form.get('note', '').strip()
    product_name = ''

    if product_id:
        product = Product.query.filter_by(id=int(product_id), user_id=current_user.id).first_or_404()
        if quantity > product.quantity:
            flash(f'Insufficient stock. Available: {product.quantity}', 'danger')
            return redirect(url_for('lending.customer_detail', customer_id=customer_id))
        product.quantity -= quantity
        product_name = product.name
        if not unit_price:
            unit_price = product.selling_price

    total_amount = unit_price * quantity
    txn = BorrowTransaction(
        customer_id=customer_id, user_id=current_user.id,
        product_id=int(product_id) if product_id else None,
        product_name=product_name, quantity=quantity,
        unit_price=unit_price, total_amount=total_amount, note=note,
    )
    customer.total_borrowed += total_amount
    db.session.add(txn)
    db.session.commit()
    flash(f'Borrow recorded — ₹{total_amount:.2f}', 'success')
    return redirect(url_for('lending.customer_detail', customer_id=customer_id))


@lending_bp.route('/lending/payment', methods=['POST'])
@login_required
def payment():
    customer_id = int(request.form.get('customer_id'))
    customer    = Customer.query.filter_by(id=customer_id, user_id=current_user.id).first_or_404()
    amount      = float(request.form.get('amount', 0) or 0)
    note        = request.form.get('note', '').strip()
    if amount <= 0:
        flash('Invalid payment amount.', 'danger')
        return redirect(url_for('lending.customer_detail', customer_id=customer_id))
    pay = Payment(customer_id=customer_id, user_id=current_user.id, amount=amount, note=note)
    customer.total_paid += amount
    db.session.add(pay)
    db.session.commit()
    flash(f'Payment of ₹{amount:.2f} recorded!', 'success')
    return redirect(url_for('lending.customer_detail', customer_id=customer_id))


@lending_bp.route('/lending/delete_customer/<int:customer_id>', methods=['POST'])
@login_required
def delete_customer(customer_id):
    customer = Customer.query.filter_by(id=customer_id, user_id=current_user.id).first_or_404()
    db.session.delete(customer)
    db.session.commit()
    flash('Customer deleted.', 'warning')
    return redirect(url_for('lending.index'))
