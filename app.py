import os
from datetime import datetime, date, timedelta
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, send_file
from config import Config
from models import db, CompanySettings, Customer, Product, Quotation, QuotationItem, TermsCondition, BankDetail
from utils import format_inr, amount_to_words, calculate_taxes, INDIAN_STATES
from pdf_generator import generate_quotation_pdf

app = Flask(__name__)
app.config.from_object(Config)
db.init_app(app)

# Custom Jinja filters
@app.template_filter('format_currency')
def jinja_format_currency(value, decimals=2):
    return format_inr(value, decimals)

@app.context_processor
def inject_global_context():
    company = CompanySettings.query.first()
    return {
        'company': company,
        'current_year': datetime.now().year,
        'db_status': Config.DB_TYPE,
        'indian_states': INDIAN_STATES
    }

def get_next_quotation_no():
    """Generates an automatically calculated, unique sequential quotation number."""
    year = datetime.now().year
    # Find all quotations for current year
    quotes = Quotation.query.filter(Quotation.quotation_no.like(f'QT-{year}-%')).all()
    max_seq = 0
    for q in quotes:
        try:
            parts = q.quotation_no.split('-')
            seq = int(parts[-1])
            if seq > max_seq:
                max_seq = seq
        except (ValueError, IndexError):
            pass
            
    if max_seq > 0:
        next_seq = max_seq + 1
    else:
        next_seq = 2816 if Quotation.query.count() == 0 else Quotation.query.count() + 1

    candidate = f"QT-{year}-{next_seq:04d}" if next_seq < 1000 else f"QT-{year}-{next_seq}"
    # Ensure candidate is strictly unique
    while Quotation.query.filter_by(quotation_no=candidate).first():
        next_seq += 1
        candidate = f"QT-{year}-{next_seq:04d}" if next_seq < 1000 else f"QT-{year}-{next_seq}"
        
    return candidate


def seed_initial_data():
    """Seeds the fixed ITDC company details, default terms, reference products, and initial quote."""
    if not CompanySettings.query.first():
        company = CompanySettings(
            company_name='ITDC',
            full_name='Information Technology Distribution Company',
            address_line1='No. 11, 2nd Street, Tatabad',
            address_line2='Sivananda Colony',
            city='Coimbatore',
            pincode='641012',
            state='Tamil Nadu',
            country='India',
            state_code='33',
            gstin='33ECEPR2227C1Z0',
            phone1='9384248383',
            phone2='9585123475',
            email='itdccoimbatore@gmail.com',
            logo_path='static/img/itdc_logo_round.png',
            executive_name='',
            executive_phone='9384248383',
            executive_email='itdccoimbatore@gmail.com'
        )
        db.session.add(company)
        db.session.commit()

    if not BankDetail.query.first():
        bank = BankDetail(
            company_name='ITDC',
            bank_name='',
            account_number='',
            ifsc_code='',
            branch_name='Coimbatore',
            account_type='Current Account',
            is_active=False,
            display_placeholder=True
        )
        db.session.add(bank)
        db.session.commit()

    if TermsCondition.query.filter_by(quotation_id=None).count() == 0:
        default_terms = [
            "Prices quoted are inclusive of Sales and Service Tax.",
            "Project Period: 1 Week from Purchase Order date.",
            "Quote valid for 2 days from quotation date.",
            "Payment Terms: 100% Advance.",
            "Warranty: OEM Warranty."
        ]
        for idx, t in enumerate(default_terms, 1):
            db.session.add(TermsCondition(term_text=t, sort_order=idx, is_default=True))
        db.session.commit()

    # Seed official saved products catalog if empty
    if Product.query.count() == 0:
        official_products = [
            {
                'name': 'Lenovo Thinkpad E14 Core 7',
                'description': 'Lenovo Thinkpad E14- 21T9005VIG/ Intel Core 7 Processor@240H /16GB Ram/512GB SSD/14"WUXGA/Win11 Pro/3yrs Premier Support With Bag',
                'unit_price': 112000.0,
                'uom': 'Nos',
                'gst_rate': 18.0,
                'category': 'Laptops'
            },
            {
                'name': '16GB DDR5 5600Mhz Laptop RAM',
                'description': 'Additional 16GB DDR5 5600Mhz Laptop Ram',
                'unit_price': 21900.0,
                'uom': 'Nos',
                'gst_rate': 18.0,
                'category': 'Components & Memory'
            },
            {
                'name': 'Benq GW2790Q 27" QHD Monitor',
                'description': 'Benq GW2790Q 27" QHD Monitor',
                'unit_price': 13250.0,
                'uom': 'Nos',
                'gst_rate': 18.0,
                'category': 'Monitors & Displays'
            },
            {
                'name': 'Logitech K120 Wired Keyboard',
                'description': 'Logitech K120 wired Keyboard',
                'unit_price': 550.0,
                'uom': 'Nos',
                'gst_rate': 18.0,
                'category': 'Peripherals'
            },
            {
                'name': 'Lenovo Ideapad Slim3 Core i7',
                'description': 'Lenovo Ideapad Slim3 Intel Core i7 Processor@13th Gen13620H/16GB DDR5/512SSD/15.3"IPS Display Windows11SL/MSO/One Year Warranty /83K100CJIN',
                'unit_price': 76990.0,
                'uom': 'Nos',
                'gst_rate': 18.0,
                'category': 'Laptops'
            },
            {
                'name': 'MSI Crosshair 18HX Ultra 9 Gaming Laptop',
                'description': 'MSI Crosshair 18HX AIA2XWGXKG-096IN Laptop Intel Ultra 9 Processor@275HX/32GB Ram/1TBSSD/RTX5070 12GB raphics/IPS QHD+18 240Hz/24 Zone RGB /Window 11 home 2Years Warranty',
                'unit_price': 252900.0,
                'uom': 'Nos',
                'gst_rate': 18.0,
                'category': 'High-End Laptops'
            },
            {
                'name': 'Microsoft Windows 11 Pro 64-bit License',
                'description': 'Microsoft® Windows Professional 11 64-bit All Languages (license via email)',
                'unit_price': 12250.0,
                'uom': 'Nos',
                'gst_rate': 18.0,
                'category': 'Software & Licenses'
            }
        ]
        for p_data in official_products:
            db.session.add(Product(**p_data))
        db.session.commit()

    # Seed sample customer and quotation if database has no quotations
    if Quotation.query.count() == 0:
        cust = Customer(
            name='Nava Sys Technologies',
            company_name='Nava Sys Technologies',
            billing_address='202A, Kamarajar Road, Coimbatore,\nCoimbatore, Tamil Nadu, India',
            state='Tamil Nadu',
            state_code='33',
            gstin='33AAHFA7876M1ZX',
            phone='+91 8850925764',
            email='sales@navasys.com'
        )
        db.session.add(cust)
        db.session.commit()

        sample_items = [
            {'description': 'Lenovo Thinkpad E14- 21T9005VIG/ Intel Core 7 Processor@240H /16GB Ram/512GB SSD/14"WUXGA/Win11 Pro/3yrs Premier Support With Bag', 'quantity': 15, 'unit_price': 112000, 'uom': 'Nos', 'gst_rate': 18.0},
            {'description': 'Additional 16GB DDR5 5600Mhz Laptop Ram', 'quantity': 15, 'unit_price': 21900, 'uom': 'Nos', 'gst_rate': 18.0},
            {'description': 'Benq GW2790Q 27" QHD Monitor', 'quantity': 15, 'unit_price': 13250, 'uom': 'Nos', 'gst_rate': 18.0},
            {'description': 'Logitech K120 wired Keyboard', 'quantity': 15, 'unit_price': 550, 'uom': 'Nos', 'gst_rate': 18.0},
            {'description': 'Lenovo Ideapad Slim3 Intel Core i7 Processor@13th Gen13620H/16GB DDR5/512SSD/15.3"IPS Display Windows11SL/MSO/One Year Warranty /83K100CJIN', 'quantity': 2, 'unit_price': 76990, 'uom': 'Nos', 'gst_rate': 18.0},
            {'description': 'MSI Crosshair 18HX AIA2XWGXKG-096IN Laptop Intel Ultra 9 Processor@275HX/32GB Ram/1TBSSD/RTX5070 12GB raphics/IPS QHD+18 240Hz/24 Zone RGB /Window 11 home 2Years Warranty', 'quantity': 1, 'unit_price': 252900, 'uom': 'Nos', 'gst_rate': 18.0},
            {'description': 'Microsoft® Windows Professional 11 64-bit All Languages (license via email)', 'quantity': 1, 'unit_price': 12250, 'uom': 'Nos', 'gst_rate': 18.0}
        ]

        calc = calculate_taxes(sample_items, '33', '33')

        quote = Quotation(
            quotation_no='QT-2026-2816',
            quotation_date=datetime.now().strftime('%d %b %Y'),
            validity_date=(datetime.now() + timedelta(days=2)).strftime('%d %b %Y'),
            validity_days=2,
            payment_terms='100% Advance',
            delivery_period='1 Week from Purchase Order date',
            warranty='OEM Warranty',
            customer_id=cust.id,
            customer_name=cust.name,
            billing_address=cust.billing_address,
            customer_state=cust.state,
            customer_state_code=cust.state_code,
            customer_gstin=cust.gstin,
            customer_phone=cust.phone,
            customer_email=cust.email,
            is_interstate=calc['is_interstate'],
            subtotal=calc['subtotal'],
            cgst_rate=9.0,
            cgst_amount=calc['cgst_amount'],
            sgst_rate=9.0,
            sgst_amount=calc['sgst_amount'],
            igst_rate=18.0,
            igst_amount=calc['igst_amount'],
            total_gst=calc['total_gst'],
            grand_total=calc['grand_total'],
            amount_in_words=calc['amount_in_words'],
            executive_name='',
            executive_phone='9384248383',
            executive_email='itdccoimbatore@gmail.com',
            status='Sent'
        )
        db.session.add(quote)
        db.session.flush()

        for itm in calc['items']:
            db.session.add(QuotationItem(
                quotation_id=quote.id,
                serial_no=itm['serial_no'],
                description=itm['description'],
                quantity=itm['quantity'],
                unit_price=itm['unit_price'],
                uom=itm['uom'],
                gst_rate=itm['gst_rate'],
                total_value=itm['total_value']
            ))

        db.session.commit()


# =============================================================================
# ROUTES
# =============================================================================

@app.route('/')
def dashboard():
    total_count = Quotation.query.count()
    accepted_count = Quotation.query.filter_by(status='Accepted').count()
    customer_count = Customer.query.count()
    product_count = Product.query.count()
    
    all_quotes = Quotation.query.all()
    total_value = sum(q.grand_total for q in all_quotes)
    
    recent_quotations = Quotation.query.order_by(Quotation.id.desc()).limit(10).all()
    
    return render_template(
        'dashboard.html',
        total_count=total_count,
        accepted_count=accepted_count,
        customer_count=customer_count,
        product_count=product_count,
        total_value_formatted=format_inr(total_value),
        recent_quotations=recent_quotations
    )


@app.route('/quotations')
def quotations_list():
    search = request.args.get('q', '').strip()
    status_filter = request.args.get('status', '').strip()
    tax_filter = request.args.get('tax_type', '').strip()
    customer_filter = request.args.get('customer_id', type=int)
    
    query = Quotation.query
    if search:
        query = query.filter(
            (Quotation.quotation_no.ilike(f'%{search}%')) |
            (Quotation.customer_name.ilike(f'%{search}%')) |
            (Quotation.customer_phone.ilike(f'%{search}%')) |
            (Quotation.customer_gstin.ilike(f'%{search}%'))
        )
    if status_filter:
        query = query.filter(Quotation.status == status_filter)
    if tax_filter == 'intra':
        query = query.filter(Quotation.is_interstate == False)
    elif tax_filter == 'inter':
        query = query.filter(Quotation.is_interstate == True)
    if customer_filter:
        query = query.filter(Quotation.customer_id == customer_filter)
        
    quotations = query.order_by(Quotation.id.desc()).all()
    
    return render_template(
        'quotations_list.html',
        quotations=quotations,
        search_query=search,
        status_filter=status_filter,
        tax_filter=tax_filter
    )


@app.route('/quotation/new', methods=['GET', 'POST'])
def new_quotation():
    company = CompanySettings.query.first()
    customers = Customer.query.order_by(Customer.name).all()
    products = Product.query.order_by(Product.name).all()
    banks = BankDetail.query.all()
    default_terms_objs = TermsCondition.query.filter_by(quotation_id=None).order_by(TermsCondition.sort_order).all()
    default_terms = [t.term_text for t in default_terms_objs]
    
    if request.method == 'POST':
        try:
            # Customer details
            cust_name = request.form.get('customer_name', '').strip()
            billing_address = request.form.get('billing_address', '').strip()
            cust_state = request.form.get('customer_state', 'Tamil Nadu').strip()
            cust_state_code = request.form.get('customer_state_code', '33').strip()
            cust_gstin = request.form.get('customer_gstin', '').strip().upper()
            cust_phone = request.form.get('customer_phone', '').strip()
            cust_email = request.form.get('customer_email', '').strip()
            
            customer = Customer.query.filter_by(name=cust_name).first()
            if not customer:
                customer = Customer(
                    name=cust_name,
                    billing_address=billing_address,
                    state=cust_state,
                    state_code=cust_state_code,
                    gstin=cust_gstin,
                    phone=cust_phone,
                    email=cust_email
                )
                db.session.add(customer)
                db.session.flush()

            # Unique quotation number handling
            requested_no = request.form.get('quotation_no', '').strip()
            if not requested_no or Quotation.query.filter_by(quotation_no=requested_no).first():
                quotation_no = get_next_quotation_no()
            else:
                quotation_no = requested_no
                
            quotation_date = request.form.get('quotation_date', '').strip() or datetime.now().strftime('%d %b %Y')
            validity_days = int(request.form.get('validity_days', 2) or 2)
            validity_date = request.form.get('validity_date', '').strip()
            payment_terms = request.form.get('payment_terms', '100% Advance').strip()
            delivery_period = request.form.get('delivery_period', '1 Week from Purchase Order date').strip()
            warranty = request.form.get('warranty', 'OEM Warranty').strip()
            status = request.form.get('status', 'Draft')
            bank_id = request.form.get('bank_id') or None
            if bank_id:
                bank_id = int(bank_id)
                
            executive_name = request.form.get('executive_name', '').strip()
            executive_phone = request.form.get('executive_phone', '').strip() or company.phone1
            executive_email = request.form.get('executive_email', '').strip() or company.email

            # Product line items
            descriptions = request.form.getlist('item_description[]')
            quantities = request.form.getlist('item_quantity[]')
            unit_prices = request.form.getlist('item_unit_price[]')
            uoms = request.form.getlist('item_uom[]')
            gst_rates = request.form.getlist('item_gst_rate[]')
            
            raw_items = []
            for i in range(len(descriptions)):
                if descriptions[i].strip():
                    raw_items.append({
                        'description': descriptions[i],
                        'quantity': quantities[i] if i < len(quantities) else 1,
                        'unit_price': unit_prices[i] if i < len(unit_prices) else 0,
                        'uom': uoms[i] if i < len(uoms) else 'Nos',
                        'gst_rate': gst_rates[i] if i < len(gst_rates) else 18.0
                    })
                    
            if not raw_items:
                flash('Please add at least one product or service line item.', 'danger')
                return redirect(url_for('new_quotation'))

            calc = calculate_taxes(raw_items, cust_state_code, company.state_code)

            quotation = Quotation(
                quotation_no=quotation_no,
                quotation_date=quotation_date,
                validity_date=validity_date,
                validity_days=validity_days,
                payment_terms=payment_terms,
                delivery_period=delivery_period,
                warranty=warranty,
                customer_id=customer.id,
                customer_name=cust_name,
                billing_address=billing_address,
                customer_state=cust_state,
                customer_state_code=cust_state_code,
                customer_gstin=cust_gstin,
                customer_phone=cust_phone,
                customer_email=cust_email,
                is_interstate=calc['is_interstate'],
                subtotal=calc['subtotal'],
                cgst_rate=9.0,
                cgst_amount=calc['cgst_amount'],
                sgst_rate=9.0,
                sgst_amount=calc['sgst_amount'],
                igst_rate=18.0,
                igst_amount=calc['igst_amount'],
                total_gst=calc['total_gst'],
                grand_total=calc['grand_total'],
                amount_in_words=calc['amount_in_words'],
                executive_name=executive_name,
                executive_phone=executive_phone,
                executive_email=executive_email,
                bank_id=bank_id,
                status=status
            )
            db.session.add(quotation)
            db.session.flush()

            # Add line items
            for itm in calc['items']:
                db.session.add(QuotationItem(
                    quotation_id=quotation.id,
                    serial_no=itm['serial_no'],
                    description=itm['description'],
                    quantity=itm['quantity'],
                    unit_price=itm['unit_price'],
                    uom=itm['uom'],
                    gst_rate=itm['gst_rate'],
                    total_value=itm['total_value']
                ))

            # Add custom terms
            term_texts = request.form.getlist('term_text[]')
            for s_idx, t_text in enumerate(term_texts, 1):
                if t_text.strip():
                    db.session.add(TermsCondition(
                        quotation_id=quotation.id,
                        term_text=t_text.strip(),
                        sort_order=s_idx,
                        is_default=False
                    ))

            db.session.commit()
            flash(f"Quotation {quotation.quotation_no} created successfully!", 'success')

            action = request.form.get('action')
            if action == 'save_and_pdf':
                return redirect(url_for('download_pdf', q_id=quotation.id))
            return redirect(url_for('view_quotation', q_id=quotation.id))

        except Exception as e:
            db.session.rollback()
            flash(f"Error creating quotation: {str(e)}", 'danger')

    preselected_cust_id = request.args.get('customer_id')
    today_str = datetime.now().strftime('%d %b %Y')
    validity_str = (datetime.now() + timedelta(days=2)).strftime('%d %b %Y')
    next_quote_no = get_next_quotation_no()

    return render_template(
        'quotation_form.html',
        is_edit=False,
        customers=customers,
        products=products,
        banks=banks,
        default_terms=default_terms,
        today_date=today_str,
        default_validity_date=validity_str,
        next_quotation_no=next_quote_no,
        preselected_cust_id=preselected_cust_id
    )


@app.route('/quotation/<int:q_id>')
def view_quotation(q_id):
    quotation = db.session.get(Quotation, q_id)
    if not quotation:
        flash('Quotation not found.', 'danger')
        return redirect(url_for('quotations_list'))
    bank = db.session.get(BankDetail, quotation.bank_id) if quotation.bank_id else BankDetail.query.filter_by(is_active=True).first()
    return render_template('quotation_view.html', quotation=quotation, bank=bank)


@app.route('/quotation/<int:q_id>/edit', methods=['GET', 'POST'])
def edit_quotation(q_id):
    quotation = db.session.get(Quotation, q_id)
    if not quotation:
        flash('Quotation not found.', 'danger')
        return redirect(url_for('quotations_list'))
    company = CompanySettings.query.first()
    customers = Customer.query.order_by(Customer.name).all()
    products = Product.query.order_by(Product.name).all()
    banks = BankDetail.query.all()
    default_terms_objs = TermsCondition.query.filter_by(quotation_id=None).order_by(TermsCondition.sort_order).all()
    default_terms = [t.term_text for t in default_terms_objs]

    if request.method == 'POST':
        try:
            quotation.customer_name = request.form.get('customer_name', '').strip()
            quotation.billing_address = request.form.get('billing_address', '').strip()
            quotation.customer_state = request.form.get('customer_state', 'Tamil Nadu').strip()
            quotation.customer_state_code = request.form.get('customer_state_code', '33').strip()
            quotation.customer_gstin = request.form.get('customer_gstin', '').strip().upper()
            quotation.customer_phone = request.form.get('customer_phone', '').strip()
            quotation.customer_email = request.form.get('customer_email', '').strip()

            quotation.quotation_no = request.form.get('quotation_no', '').strip()
            quotation.quotation_date = request.form.get('quotation_date', '').strip()
            quotation.validity_days = int(request.form.get('validity_days', 2) or 2)
            quotation.validity_date = request.form.get('validity_date', '').strip()
            quotation.payment_terms = request.form.get('payment_terms', '100% Advance').strip()
            quotation.delivery_period = request.form.get('delivery_period', '1 Week from Purchase Order date').strip()
            quotation.warranty = request.form.get('warranty', 'OEM Warranty').strip()
            quotation.status = request.form.get('status', quotation.status)
            
            bank_id = request.form.get('bank_id') or None
            quotation.bank_id = int(bank_id) if bank_id else None
            
            quotation.executive_name = request.form.get('executive_name', '').strip()
            quotation.executive_phone = request.form.get('executive_phone', '').strip() or company.phone1
            quotation.executive_email = request.form.get('executive_email', '').strip() or company.email

            # Process items
            descriptions = request.form.getlist('item_description[]')
            quantities = request.form.getlist('item_quantity[]')
            unit_prices = request.form.getlist('item_unit_price[]')
            uoms = request.form.getlist('item_uom[]')
            gst_rates = request.form.getlist('item_gst_rate[]')

            raw_items = []
            for i in range(len(descriptions)):
                if descriptions[i].strip():
                    raw_items.append({
                        'description': descriptions[i],
                        'quantity': quantities[i] if i < len(quantities) else 1,
                        'unit_price': unit_prices[i] if i < len(unit_prices) else 0,
                        'uom': uoms[i] if i < len(uoms) else 'Nos',
                        'gst_rate': gst_rates[i] if i < len(gst_rates) else 18.0
                    })

            if not raw_items:
                flash('At least one product item is required.', 'danger')
                return redirect(url_for('edit_quotation', q_id=quotation.id))

            calc = calculate_taxes(raw_items, quotation.customer_state_code, company.state_code)
            quotation.is_interstate = calc['is_interstate']
            quotation.subtotal = calc['subtotal']
            quotation.cgst_amount = calc['cgst_amount']
            quotation.sgst_amount = calc['sgst_amount']
            quotation.igst_amount = calc['igst_amount']
            quotation.total_gst = calc['total_gst']
            quotation.grand_total = calc['grand_total']
            quotation.amount_in_words = calc['amount_in_words']

            # Remove old items and terms
            QuotationItem.query.filter_by(quotation_id=quotation.id).delete()
            TermsCondition.query.filter_by(quotation_id=quotation.id).delete()

            # Add new items
            for itm in calc['items']:
                db.session.add(QuotationItem(
                    quotation_id=quotation.id,
                    serial_no=itm['serial_no'],
                    description=itm['description'],
                    quantity=itm['quantity'],
                    unit_price=itm['unit_price'],
                    uom=itm['uom'],
                    gst_rate=itm['gst_rate'],
                    total_value=itm['total_value']
                ))

            # Add new terms
            term_texts = request.form.getlist('term_text[]')
            for s_idx, t_text in enumerate(term_texts, 1):
                if t_text.strip():
                    db.session.add(TermsCondition(
                        quotation_id=quotation.id,
                        term_text=t_text.strip(),
                        sort_order=s_idx,
                        is_default=False
                    ))

            db.session.commit()
            flash(f"Quotation {quotation.quotation_no} updated successfully!", 'success')

            action = request.form.get('action')
            if action == 'save_and_pdf':
                return redirect(url_for('download_pdf', q_id=quotation.id))
            return redirect(url_for('view_quotation', q_id=quotation.id))

        except Exception as e:
            db.session.rollback()
            flash(f"Error updating quotation: {str(e)}", 'danger')

    return render_template(
        'quotation_form.html',
        is_edit=True,
        quotation=quotation,
        customers=customers,
        products=products,
        banks=banks,
        default_terms=default_terms,
        preselected_cust_id=None
    )


@app.route('/quotation/<int:q_id>/pdf')
def download_pdf(q_id):
    quotation = db.session.get(Quotation, q_id)
    if not quotation:
        flash('Quotation not found.', 'danger')
        return redirect(url_for('quotations_list'))
    company = CompanySettings.query.first()
    bank = db.session.get(BankDetail, quotation.bank_id) if quotation.bank_id else BankDetail.query.filter_by(is_active=True).first()
    
    base_dir = os.path.dirname(os.path.abspath(__file__))
    pdf_dir = os.path.join(base_dir, 'generated_pdfs')
    try:
        os.makedirs(pdf_dir, exist_ok=True)
        test_write = os.path.join(pdf_dir, '.write_check')
        with open(test_write, 'w') as fh:
            fh.write('')
        os.remove(test_write)
    except OSError:
        pdf_dir = '/tmp/generated_pdfs'
        os.makedirs(pdf_dir, exist_ok=True)

    pdf_filename = f"ITDC_Quotation_{quotation.quotation_no.replace('/', '_')}.pdf"
    pdf_path = os.path.join(pdf_dir, pdf_filename)
    
    generate_quotation_pdf(quotation, company, bank=bank, output_path=pdf_path)
    
    return send_file(
        pdf_path,
        as_attachment=True,
        download_name=pdf_filename,
        mimetype='application/pdf'
    )


@app.route('/quotation/<int:q_id>/print')
def print_quotation(q_id):
    quotation = db.session.get(Quotation, q_id)
    if not quotation:
        flash('Quotation not found.', 'danger')
        return redirect(url_for('quotations_list'))
    company = CompanySettings.query.first()
    bank = db.session.get(BankDetail, quotation.bank_id) if quotation.bank_id else BankDetail.query.filter_by(is_active=True).first()
    return render_template('quotation_print.html', quotation=quotation, company=company, bank=bank)


@app.route('/quotation/<int:q_id>/duplicate', methods=['POST'])
def duplicate_quotation(q_id):
    original = db.session.get(Quotation, q_id)
    if not original:
        flash('Quotation not found.', 'danger')
        return redirect(url_for('quotations_list'))
    new_quote_no = get_next_quotation_no()
    today_str = datetime.now().strftime('%d %b %Y')
    validity_str = (datetime.now() + timedelta(days=original.validity_days or 2)).strftime('%d %b %Y')
    
    copy_quote = Quotation(
        quotation_no=new_quote_no,
        quotation_date=today_str,
        validity_date=validity_str,
        validity_days=original.validity_days,
        payment_terms=original.payment_terms,
        delivery_period=original.delivery_period,
        warranty=original.warranty,
        customer_id=original.customer_id,
        customer_name=original.customer_name,
        billing_address=original.billing_address,
        customer_state=original.customer_state,
        customer_state_code=original.customer_state_code,
        customer_gstin=original.customer_gstin,
        customer_phone=original.customer_phone,
        customer_email=original.customer_email,
        is_interstate=original.is_interstate,
        subtotal=original.subtotal,
        cgst_rate=original.cgst_rate,
        cgst_amount=original.cgst_amount,
        sgst_rate=original.sgst_rate,
        sgst_amount=original.sgst_amount,
        igst_rate=original.igst_rate,
        igst_amount=original.igst_amount,
        total_gst=original.total_gst,
        grand_total=original.grand_total,
        amount_in_words=original.amount_in_words,
        executive_name=original.executive_name,
        executive_phone=original.executive_phone,
        executive_email=original.executive_email,
        bank_id=original.bank_id,
        status='Draft'
    )
    db.session.add(copy_quote)
    db.session.flush()

    for itm in original.items:
        db.session.add(QuotationItem(
            quotation_id=copy_quote.id,
            serial_no=itm.serial_no,
            description=itm.description,
            quantity=itm.quantity,
            unit_price=itm.unit_price,
            uom=itm.uom,
            gst_rate=itm.gst_rate,
            total_value=itm.total_value
        ))

    for t in original.terms:
        db.session.add(TermsCondition(
            quotation_id=copy_quote.id,
            term_text=t.term_text,
            sort_order=t.sort_order,
            is_default=False
        ))

    db.session.commit()
    flash(f"Quotation duplicated as {new_quote_no}!", 'success')
    return redirect(url_for('edit_quotation', q_id=copy_quote.id))


@app.route('/quotation/<int:q_id>/status', methods=['POST'])
def change_status(q_id):
    quotation = db.session.get(Quotation, q_id)
    if not quotation:
        return jsonify({'success': False, 'error': 'Quotation not found'}), 404
    data = request.get_json() or {}
    new_status = data.get('status')
    if new_status in ['Draft', 'Sent', 'Accepted', 'Declined']:
        quotation.status = new_status
        db.session.commit()
        return jsonify({'success': True, 'status': new_status})
    return jsonify({'success': False, 'error': 'Invalid status'}), 400


@app.route('/quotation/<int:q_id>/delete', methods=['POST'])
def delete_quotation(q_id):
    quotation = db.session.get(Quotation, q_id)
    if not quotation:
        return jsonify({'success': False, 'error': 'Quotation not found'}), 404
    q_no = quotation.quotation_no
    db.session.delete(quotation)
    db.session.commit()
    flash(f"Quotation {q_no} deleted successfully.", 'info')
    return jsonify({'success': True})


# =============================================================================
# PRODUCTS CATALOG ROUTES (Point 6)
# =============================================================================

@app.route('/products')
def products_list():
    products = Product.query.order_by(Product.name).all()
    return render_template('products.html', products=products)


@app.route('/products/add', methods=['POST'])
def add_product():
    name = request.form.get('name', '').strip()
    description = request.form.get('description', '').strip()
    unit_price = float(request.form.get('unit_price', 0) or 0)
    uom = request.form.get('uom', 'Nos').strip()
    gst_rate = float(request.form.get('gst_rate', 18.0) or 18.0)
    category = request.form.get('category', 'IT Hardware').strip()

    if not name or not description:
        flash('Product name and description are required.', 'danger')
        return redirect(url_for('products_list'))

    product = Product(
        name=name,
        description=description,
        unit_price=unit_price,
        uom=uom,
        gst_rate=gst_rate,
        category=category
    )
    db.session.add(product)
    db.session.commit()
    flash(f"Product '{name}' added to catalog successfully!", 'success')
    return redirect(url_for('products_list'))


@app.route('/products/<int:p_id>/edit', methods=['POST'])
def edit_product(p_id):
    product = db.session.get(Product, p_id)
    if not product:
        flash('Product not found.', 'danger')
        return redirect(url_for('products_list'))

    product.name = request.form.get('name', '').strip()
    product.description = request.form.get('description', '').strip()
    product.unit_price = float(request.form.get('unit_price', product.unit_price) or product.unit_price)
    product.uom = request.form.get('uom', 'Nos').strip()
    product.gst_rate = float(request.form.get('gst_rate', 18.0) or 18.0)
    product.category = request.form.get('category', 'IT Hardware').strip()

    db.session.commit()
    flash(f"Product '{product.name}' updated successfully!", 'success')
    return redirect(url_for('products_list'))


@app.route('/products/<int:p_id>/delete', methods=['POST'])
def delete_product(p_id):
    product = db.session.get(Product, p_id)
    if not product:
        flash('Product not found.', 'danger')
        return redirect(url_for('products_list'))
    p_name = product.name
    db.session.delete(product)
    db.session.commit()
    flash(f"Product '{p_name}' deleted successfully.", 'info')
    return redirect(url_for('products_list'))


@app.route('/api/products')
def api_products_list():
    products = Product.query.order_by(Product.name).all()
    return jsonify({
        'success': True,
        'products': [{
            'id': p.id,
            'name': p.name,
            'description': p.description,
            'unit_price': p.unit_price,
            'uom': p.uom,
            'gst_rate': p.gst_rate,
            'category': p.category
        } for p in products]
    })


# =============================================================================
# CUSTOMERS ROUTES
# =============================================================================

@app.route('/customers')
def customers_list():
    customers = Customer.query.order_by(Customer.name).all()
    return render_template('customers.html', customers=customers)


@app.route('/customers/add', methods=['POST'])
def add_customer():
    name = request.form.get('name', '').strip()
    billing_address = request.form.get('billing_address', '').strip()
    state = request.form.get('state', 'Tamil Nadu').strip()
    state_code = request.form.get('state_code', '33').strip()
    gstin = request.form.get('gstin', '').strip().upper()
    phone = request.form.get('phone', '').strip()
    email = request.form.get('email', '').strip()

    if not name or not billing_address:
        flash('Customer name and billing address are required.', 'danger')
        return redirect(url_for('customers_list'))

    cust = Customer(
        name=name,
        company_name=name,
        billing_address=billing_address,
        state=state,
        state_code=state_code,
        gstin=gstin,
        phone=phone,
        email=email
    )
    db.session.add(cust)
    db.session.commit()
    flash(f"Customer '{name}' added successfully!", 'success')
    return redirect(url_for('customers_list'))


@app.route('/customers/<int:c_id>/edit', methods=['POST'])
def edit_customer(c_id):
    cust = db.session.get(Customer, c_id)
    if not cust:
        flash('Customer not found.', 'danger')
        return redirect(url_for('customers_list'))
    cust.name = request.form.get('name', '').strip()
    cust.billing_address = request.form.get('billing_address', '').strip()
    cust.state = request.form.get('state', 'Tamil Nadu').strip()
    cust.state_code = request.form.get('state_code', '33').strip()
    cust.gstin = request.form.get('gstin', '').strip().upper()
    cust.phone = request.form.get('phone', '').strip()
    cust.email = request.form.get('email', '').strip()

    db.session.commit()
    flash(f"Customer '{cust.name}' updated successfully!", 'success')
    return redirect(url_for('customers_list'))


@app.route('/customers/<int:c_id>/delete', methods=['POST'])
def delete_customer(c_id):
    cust = db.session.get(Customer, c_id)
    if not cust:
        flash('Customer not found.', 'danger')
        return redirect(url_for('customers_list'))
    c_name = cust.name
    db.session.delete(cust)
    db.session.commit()
    flash(f"Customer '{c_name}' deleted successfully.", 'info')
    return redirect(url_for('customers_list'))


# =============================================================================
# SETTINGS ROUTES
# =============================================================================

@app.route('/settings')
def settings_page():
    company = CompanySettings.query.first()
    bank = BankDetail.query.first()
    default_terms_objs = TermsCondition.query.filter_by(quotation_id=None).order_by(TermsCondition.sort_order).all()
    default_terms_text = "\n".join([t.term_text for t in default_terms_objs])

    return render_template(
        'settings.html',
        company=company,
        bank=bank,
        default_terms_text=default_terms_text,
        mysql_host=Config.MYSQL_HOST,
        mysql_port=Config.MYSQL_PORT,
        mysql_user=Config.MYSQL_USER,
        mysql_db=Config.MYSQL_DB
    )


@app.route('/settings/company', methods=['POST'])
def save_company_settings():
    company = CompanySettings.query.first()
    if not company:
        company = CompanySettings()
        db.session.add(company)

    company.company_name = request.form.get('company_name', 'ITDC').strip()
    company.full_name = request.form.get('full_name', 'Information Technology Distribution Company').strip()
    company.address_line1 = request.form.get('address_line1', '').strip()
    company.address_line2 = request.form.get('address_line2', '').strip()
    company.city = request.form.get('city', 'Coimbatore').strip()
    company.pincode = request.form.get('pincode', '641012').strip()
    company.state = request.form.get('state', 'Tamil Nadu').strip()
    company.state_code = request.form.get('state_code', '33').strip()
    company.gstin = request.form.get('gstin', '').strip().upper()
    company.phone1 = request.form.get('phone1', '').strip()
    company.phone2 = request.form.get('phone2', '').strip()
    company.email = request.form.get('email', '').strip()

    company.executive_name = request.form.get('executive_name', '').strip()
    company.executive_phone = request.form.get('executive_phone', '').strip() or company.phone1
    company.executive_email = request.form.get('executive_email', '').strip() or company.email

    db.session.commit()
    flash('ITDC Permanent Company Settings updated successfully!', 'success')
    return redirect(url_for('settings_page'))


@app.route('/settings/bank', methods=['POST'])
def save_bank_details():
    bank = BankDetail.query.first()
    if not bank:
        bank = BankDetail()
        db.session.add(bank)

    bank.company_name = request.form.get('bank_company', 'ITDC').strip()
    bank.bank_name = request.form.get('bank_name', '').strip()
    bank.account_number = request.form.get('account_number', '').strip()
    bank.ifsc_code = request.form.get('ifsc_code', '').strip().upper()
    bank.branch_name = request.form.get('branch_name', '').strip()
    bank.account_type = request.form.get('account_type', 'Current Account').strip()
    bank.is_active = (request.form.get('is_active') == '1')

    db.session.commit()
    flash('Bank details configuration saved successfully!', 'success')
    return redirect(url_for('settings_page'))


@app.route('/settings/terms', methods=['POST'])
def save_default_terms():
    terms_text = request.form.get('terms_lines', '').strip()
    lines = [line.strip() for line in terms_text.split('\n') if line.strip()]
    
    TermsCondition.query.filter_by(quotation_id=None).delete()
    for idx, line in enumerate(lines, 1):
        db.session.add(TermsCondition(term_text=line, sort_order=idx, is_default=True))
        
    db.session.commit()
    flash('Default quotation terms and conditions updated successfully!', 'success')
    return redirect(url_for('settings_page'))


@app.route('/settings/test-mysql', methods=['POST'])
def test_mysql_connection():
    import pymysql
    host = request.form.get('mysql_host', 'localhost').strip()
    port = int(request.form.get('mysql_port', 3306))
    user = request.form.get('mysql_user', 'root').strip()
    password = request.form.get('mysql_password', '')
    dbname = request.form.get('mysql_db', 'itdc_quotations').strip()

    try:
        conn = pymysql.connect(host=host, port=port, user=user, password=password, connect_timeout=3)
        with conn.cursor() as cursor:
            cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{dbname}` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;")
        conn.close()
        
        with open('.env', 'w') as f:
            f.write(f"MYSQL_HOST={host}\n")
            f.write(f"MYSQL_PORT={port}\n")
            f.write(f"MYSQL_USER={user}\n")
            f.write(f"MYSQL_PASSWORD={password}\n")
            f.write(f"MYSQL_DB={dbname}\n")

        flash(f"MySQL connection successful! Database '{dbname}' verified. Credentials saved.", 'success')
    except Exception as e:
        flash(f"MySQL connection failed: {str(e)}", 'danger')

    return redirect(url_for('settings_page'))


@app.route('/api/customer/<int:c_id>')
def api_customer_details(c_id):
    cust = db.session.get(Customer, c_id)
    if not cust:
        return jsonify({'success': False, 'error': 'Customer not found'}), 404
    return jsonify({
        'success': True,
        'customer': {
            'id': cust.id,
            'name': cust.name,
            'company_name': cust.company_name,
            'billing_address': cust.billing_address,
            'state': cust.state,
            'state_code': cust.state_code,
            'gstin': cust.gstin,
            'phone': cust.phone,
            'email': cust.email
        }
    })


@app.route('/api/calculate', methods=['POST'])
def api_calculate():
    data = request.get_json() or {}
    items = data.get('items', [])
    cust_code = data.get('customer_state_code', '33')
    company = CompanySettings.query.first()
    comp_code = company.state_code if company else '33'
    result = calculate_taxes(items, cust_code, comp_code)
    return jsonify(result)


# Initialize Database & Seed
with app.app_context():
    db.create_all()
    seed_initial_data()


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug_mode = os.environ.get('FLASK_DEBUG', '0') == '1'
    print(f"Starting ITDC Quotation Generator on http://127.0.0.1:{port} ...")
    app.run(host='0.0.0.0', port=port, debug=debug_mode)
