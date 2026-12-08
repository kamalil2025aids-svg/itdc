
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class CompanySettings(db.Model):
    __tablename__ = 'company_settings'
    
    id = db.Column(db.Integer, primary_key=True)
    company_name = db.Column(db.String(100), nullable=False, default='ITDC')
    full_name = db.Column(db.String(200), nullable=False, default='Information Technology Distribution Company')
    address_line1 = db.Column(db.String(200), nullable=False, default='No. 11, 2nd Street, Tatabad')
    address_line2 = db.Column(db.String(200), nullable=False, default='Sivananda Colony')
    city = db.Column(db.String(100), nullable=False, default='Coimbatore')
    pincode = db.Column(db.String(20), nullable=False, default='641012')
    state = db.Column(db.String(100), nullable=False, default='Tamil Nadu')
    country = db.Column(db.String(100), nullable=False, default='India')
    state_code = db.Column(db.String(10), nullable=False, default='33')
    gstin = db.Column(db.String(50), nullable=False, default='33ECEPR2227C1Z0')
    phone1 = db.Column(db.String(30), nullable=False, default='9384248383')
    phone2 = db.Column(db.String(30), nullable=False, default='9585123475')
    email = db.Column(db.String(100), nullable=False, default='itdccoimbatore@gmail.com')
    logo_path = db.Column(db.String(255), nullable=True, default='static/img/itdc_logo_round.png')
    
    # Official contact info (no fake names or phone numbers)
    executive_name = db.Column(db.String(100), nullable=True, default='')
    executive_phone = db.Column(db.String(30), nullable=True, default='9384248383')
    executive_email = db.Column(db.String(100), nullable=True, default='itdccoimbatore@gmail.com')
    
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def full_address(self):
        parts = [self.address_line1, self.address_line2, f"{self.city} – {self.pincode}", f"{self.state}, {self.country}"]
        return ", ".join([p for p in parts if p])


class Customer(db.Model):
    __tablename__ = 'customers'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    company_name = db.Column(db.String(150), nullable=True)
    billing_address = db.Column(db.Text, nullable=False)
    state = db.Column(db.String(100), nullable=False, default='Tamil Nadu')
    state_code = db.Column(db.String(10), nullable=False, default='33')
    gstin = db.Column(db.String(50), nullable=True)
    phone = db.Column(db.String(50), nullable=True)
    email = db.Column(db.String(100), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    quotations = db.relationship('Quotation', backref='customer_rel', lazy=True)


class Product(db.Model):
    """Saved products catalog for quick selection in quotations."""
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    unit_price = db.Column(db.Float, nullable=False, default=0.0)
    uom = db.Column(db.String(20), nullable=False, default='Nos')
    gst_rate = db.Column(db.Float, nullable=False, default=18.0)
    category = db.Column(db.String(100), nullable=True, default='IT Hardware')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class BankDetail(db.Model):
    __tablename__ = 'bank_details'
    
    id = db.Column(db.Integer, primary_key=True)
    company_name = db.Column(db.String(150), nullable=False, default='ITDC')
    bank_name = db.Column(db.String(150), nullable=True)
    account_number = db.Column(db.String(50), nullable=True)
    ifsc_code = db.Column(db.String(30), nullable=True)
    branch_name = db.Column(db.String(150), nullable=True)
    account_type = db.Column(db.String(50), nullable=True, default='Current Account')
    is_active = db.Column(db.Boolean, default=False)
    display_placeholder = db.Column(db.Boolean, default=True)


class TermsCondition(db.Model):
    __tablename__ = 'terms_conditions'
    
    id = db.Column(db.Integer, primary_key=True)
    quotation_id = db.Column(db.Integer, db.ForeignKey('quotations.id', ondelete='CASCADE'), nullable=True)
    term_text = db.Column(db.String(500), nullable=False)
    sort_order = db.Column(db.Integer, default=0)
    is_default = db.Column(db.Boolean, default=True)


class Quotation(db.Model):
    __tablename__ = 'quotations'
    
    id = db.Column(db.Integer, primary_key=True)
    quotation_no = db.Column(db.String(50), unique=True, nullable=False)
    quotation_date = db.Column(db.String(20), nullable=False)
    validity_date = db.Column(db.String(20), nullable=True)
    validity_days = db.Column(db.Integer, default=2)
    payment_terms = db.Column(db.String(150), default='100% Advance')
    delivery_period = db.Column(db.String(150), default='1 Week from Purchase Order date')
    warranty = db.Column(db.String(150), default='OEM Warranty')
    
    # Customer snapshot (fixed at time of quotation)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=True)
    customer_name = db.Column(db.String(150), nullable=False)
    billing_address = db.Column(db.Text, nullable=False)
    customer_state = db.Column(db.String(100), default='Tamil Nadu')
    customer_state_code = db.Column(db.String(10), default='33')
    customer_gstin = db.Column(db.String(50), nullable=True)
    customer_phone = db.Column(db.String(50), nullable=True)
    customer_email = db.Column(db.String(100), nullable=True)
    
    # Tax & totals
    is_interstate = db.Column(db.Boolean, default=False)
    subtotal = db.Column(db.Float, default=0.0)
    cgst_rate = db.Column(db.Float, default=9.0)
    cgst_amount = db.Column(db.Float, default=0.0)
    sgst_rate = db.Column(db.Float, default=9.0)
    sgst_amount = db.Column(db.Float, default=0.0)
    igst_rate = db.Column(db.Float, default=18.0)
    igst_amount = db.Column(db.Float, default=0.0)
    total_gst = db.Column(db.Float, default=0.0)
    grand_total = db.Column(db.Float, default=0.0)
    amount_in_words = db.Column(db.String(500), nullable=True)
    
    # Contact info for quotation (defaults to official ITDC phone numbers)
    executive_name = db.Column(db.String(100), default='')
    executive_phone = db.Column(db.String(50), default='9384248383')
    executive_email = db.Column(db.String(100), default='itdccoimbatore@gmail.com')
    
    # Bank snapshot
    bank_id = db.Column(db.Integer, db.ForeignKey('bank_details.id'), nullable=True)
    bank_rel = db.relationship('BankDetail', lazy=True)
    
    # Status
    status = db.Column(db.String(20), default='Draft')
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    items = db.relationship('QuotationItem', backref='quotation', cascade='all, delete-orphan', lazy=True, order_by='QuotationItem.serial_no')
    terms = db.relationship('TermsCondition', backref='quotation', cascade='all, delete-orphan', lazy=True, order_by='TermsCondition.sort_order')


class QuotationItem(db.Model):
    __tablename__ = 'quotation_items'
    
    id = db.Column(db.Integer, primary_key=True)
    quotation_id = db.Column(db.Integer, db.ForeignKey('quotations.id', ondelete='CASCADE'), nullable=False)
    serial_no = db.Column(db.Integer, nullable=False, default=1)
    description = db.Column(db.Text, nullable=False)
    quantity = db.Column(db.Float, nullable=False, default=1.0)
    unit_price = db.Column(db.Float, nullable=False, default=0.0)
    uom = db.Column(db.String(20), nullable=False, default='Nos')
    gst_rate = db.Column(db.Float, nullable=False, default=18.0)
    total_value = db.Column(db.Float, nullable=False, default=0.0)
