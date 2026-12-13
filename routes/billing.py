from flask import Blueprint, jsonify, redirect, render_template, request, url_for, flash
from flask_login import current_user, login_required
from datetime import datetime

from models import Bill, BillItem, Product, db

billing_bp = Blueprint('billing', __name__)


def generate_bill_number():
    today    = datetime.utcnow().strftime('%Y%m%d')
    last     = Bill.query.filter(Bill.bill_number.like(f'BILL-{today}-%')).order_by(Bill.bill_number.desc()).first()
    seq      = int(last.bill_number.split('-')[-1]) + 1 if last else 1
    return f'BILL-{today}-{seq:04d}'


@billing_bp.route('/billing')
@login_required
def index():
    products = Product.query.filter(
        Product.user_id == current_user.id,
        Product.quantity > 0
    ).order_by(Product.name).all()
    return render_template('billing/index.html', products=products)


@billing_bp.route('/billing/create', methods=['POST'])
@login_required
def create():
    try:
        data          = request.get_json()
        items         = data.get('items', [])
        customer_name = (data.get('customer_name') or 'Walk-in Customer').strip()
        customer_phone= (data.get('customer_phone') or '').strip()
        discount      = float(data.get('discount', 0) or 0)

        if not items:
            return jsonify({'success': False, 'message': 'No items in bill.'})

        subtotal   = 0.0
        profit     = 0.0
        bill_items = []

        for item in items:
            product = Product.query.filter_by(id=item['product_id'], user_id=current_user.id).first()
            if not product:
                return jsonify({'success': False, 'message': 'Product not found.'})
            qty = int(item['quantity'])
            if qty <= 0:
                return jsonify({'success': False, 'message': f'Invalid quantity for {product.name}.'})
            if qty > product.quantity:
                return jsonify({'success': False,
                                'message': f'Insufficient stock for "{product.name}". Available: {product.quantity}'})
            item_total  = product.selling_price * qty
            item_profit = (product.selling_price - product.cost_price) * qty
            subtotal   += item_total
            profit     += item_profit
            bill_items.append({
                'product': product, 'qty': qty,
                'unit_price': product.selling_price, 'cost_price': product.cost_price,
                'total_price': item_total, 'profit': item_profit,
                'product_name': product.name,
            })

        final_total = max(subtotal - discount, 0)
        profit      = max(profit - discount, 0)

        bill = Bill(
            user_id=current_user.id,
            bill_number=generate_bill_number(),
            customer_name=customer_name,
            customer_phone=customer_phone,
            subtotal=subtotal,
            discount=discount,
            final_total=final_total,
            profit=profit,
            bill_date=datetime.utcnow(),
        )
        db.session.add(bill)
        db.session.flush()

        for bi in bill_items:
            db.session.add(BillItem(
                bill_id=bill.id,
                product_id=bi['product'].id,
                user_id=current_user.id,
                product_name=bi['product_name'],
                quantity=bi['qty'],
                unit_price=bi['unit_price'],
                cost_price=bi['cost_price'],
                total_price=bi['total_price'],
                profit=bi['profit'],
            ))
            bi['product'].quantity -= bi['qty']

        db.session.commit()
        return jsonify({'success': True, 'bill_number': bill.bill_number, 'bill_id': bill.id})

    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)})


@billing_bp.route('/bills')
@login_required
def list_bills():
    page   = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    query  = Bill.query.filter_by(user_id=current_user.id)
    if search:
        query = query.filter(
            Bill.bill_number.ilike(f'%{search}%') | Bill.customer_name.ilike(f'%{search}%')
        )
    bills = query.order_by(Bill.bill_date.desc()).paginate(page=page, per_page=20)
    return render_template('billing/list.html', bills=bills, search=search)


@billing_bp.route('/bills/<int:bill_id>')
@login_required
def view_bill(bill_id):
    bill = Bill.query.filter_by(id=bill_id, user_id=current_user.id).first_or_404()
    return render_template('billing/view.html', bill=bill)


@billing_bp.route('/bills/delete/<int:bill_id>', methods=['POST'])
@login_required
def delete_bill(bill_id):
    bill = Bill.query.filter_by(id=bill_id, user_id=current_user.id).first_or_404()
    num  = bill.bill_number
    db.session.delete(bill)
    db.session.commit()
    flash(f'Bill {num} deleted.', 'warning')
    return redirect(url_for('billing.list_bills'))


@billing_bp.route('/billing/products/search')
@login_required
def search_products():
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
