# ITDC Professional Quotation Generator

A complete, responsive, corporate quotation generator web application designed for **ITDC (Information Technology Distribution Company)**, Coimbatore, Tamil Nadu.

This application replicates the professional two-page A4 corporate quotation layout referenced from Achme Quotation, custom-branded with ITDC's official corporate logo and details, featuring automatic GST calculation (CGST + SGST for intra-state vs IGST for inter-state), real-time Indian numbering amount-to-words, and a ReportLab PDF engine.

---

## 🌟 Key Highlights & Design Implementation

1. **Two-Page A4 PDF Layout (ReportLab Engine)**:
   - **Page 1**:
     - Corporate navy blue top accent band.
     - ITDC official logo badge & typography on the left.
     - `QUOTATION` title with rounded `Doc No` and `Date` badge on the right.
     - Side-by-side rounded information boxes:
       - **FROM**: Permanent ITDC company details (Tatabad, Coimbatore, Tamil Nadu, State Code: 33, GSTIN: 33ECEPR2227C1Z0, phone numbers, email).
       - **BILLED TO**: Customer name, address, state, state code, GSTIN, and contact details.
     - Rounded product & service line items table with columns: `S.NO`, `DESCRIPTION`, `QTY`, `UNIT PRICE (₹)`, `UOM`, `GST%`, `TOTAL VALUE (₹)`.
   - **Page 2**:
     - Matching header with ITDC branding, `Doc No`, and `Date`.
     - **Left Column**: `TERMS & CONDITIONS` with clean bullet points.
     - **Right Column**: Financial summary (`Subtotal`, `CGST`, `SGST` / `IGST`, `Total GST`, bold navy `GRAND TOTAL`, and `Amount in Words` in Indian numbering system).
     - **Middle/Bottom**:
       - `BANK DETAILS`: Configurable; displays clearly marked placeholders without inventing fake details until live account details are entered in Settings.
       - `FOR ITDC`: Authorized Signatory and official stamp box.
     - `Executive Contact Bar`: Dedicated executive name, direct phone, and email.
     - `Registered Office & Distribution Hub`: Corporate footer with office address, GSTIN, and contacts.
   - **IMPORTANT DESIGN SPECIFICATION**:
     - The "IMPORTANT NOTES" section from the reference has been **completely removed** from Page 2 without leaving empty gaps or placeholder boxes, neatly rearranging the remaining sections in perfect visual symmetry.

2. **Automatic GST & Financial Calculations**:
   - Line Item Total: $\text{Quantity} \times \text{Unit Price}$
   - Real-time detection of Intra-State vs Inter-State transactions based on Customer State Code:
     - **Intra-State (Tamil Nadu - State Code 33)**: $\text{CGST } (50\%) + \text{SGST } (50\%)$
     - **Inter-State (Other States / Union Territories)**: $\text{IGST } (100\%)$
   - Support for distinct GST tax slabs ($0\%, 5\%, 12\%, 18\%, 28\%$) on individual line items.
   - Automatic conversion to Indian Numbering Words (e.g., *Thirty One Lakh Eight Thousand Eight Hundred Sixty Three Rupees and Forty Paise Only*).
   - Dual-layer calculation: Real-time client-side calculation + server-side validation to prevent rounding errors.

3. **Web Dashboard & Quotation Management**:
   - **Dashboard**: Metric cards (Total Quotes, Value Quoted, Active Quotes, Customers Count), quick action cards, recent quotation list with status badges, and quick filter.
   - **Create / Edit Quotations**: Interactive product table with dynamic row addition/deletion, customer autofill from dropdown, state selector with auto-code, custom terms editor, bank selector.
   - **All Quotations**: Search by document number, customer name, phone, or GSTIN, with status filtering (Draft, Sent, Accepted, Declined) and tax type filtering.
   - **PDF Generation & Print**: Instant one-click PDF generation via ReportLab and browser print-optimized layout (`window.print()`).
   - **Duplicate Quotation**: 1-click clone feature creating a new quotation with a new sequence number.
   - **Customer Directory**: Customer records with billing address, GSTIN, state code, and quotation history.
   - **Company & Bank Settings**: Update permanent company details, configure bank details, edit default terms, and test MySQL connectivity.

---

## 💻 Tech Stack

- **Backend**: Python 3.11, Flask, Flask-SQLAlchemy
- **PDF Engine**: ReportLab 5.x (using Segoe UI TrueType fonts for native Unicode ₹ Rupee support)
- **Database**:
  - Primary: **MySQL** (configured via `.env` or Settings page; script included in `schema.sql`)
  - Automatic Zero-Downtime Fallback: **SQLite** (`itdc_quotations.db`) when MySQL server requires local credentials.
- **Frontend**: HTML5, CSS3, JavaScript (ES6+), Bootstrap 5.3, Bootstrap Icons

---

## 📁 Project Structure

```
ITDC QUOTATION/
├── app.py                     # Main Flask application and API endpoints
├── config.py                  # Database and configuration settings (MySQL + fallback)
├── models.py                  # SQLAlchemy ORM models (6 tables)
├── pdf_generator.py           # ReportLab 2-page A4 PDF engine matching reference
├── utils.py                   # Indian currency formatter, amount-in-words, GST logic
├── schema.sql                 # Pure MySQL DDL script with initial ITDC seed data
├── requirements.txt           # Project Python dependencies
├── test_app.py                # Automated end-to-end unit test suite
├── static/
│   ├── css/
│   │   └── style.css          # ITDC corporate navy/white theme stylesheet
│   ├── js/
│   │   ├── main.js            # General utilities & AJAX actions
│   │   └── quotation_form.js  # Dynamic rows, real-time GST & words calculation
│   └── img/
│       ├── itdc_logo.jpg      # Uploaded original ITDC logo
│       ├── itdc_logo.png      # High-res PNG logo
│       └── itdc_logo_round.png# Rounded corporate badge logo used in PDF/UI
└── templates/
    ├── base.html              # Corporate base template with sidebar and navbar
    ├── dashboard.html         # Main dashboard with stats and recent quotes
    ├── quotation_form.html    # Create / Edit quotation form
    ├── quotation_view.html    # Detailed web view resembling the A4 PDF
    ├── quotation_print.html   # Dedicated clean print view for browser printing
    ├── quotations_list.html   # Full quotation directory with search and filter
    ├── customers.html         # Customer management modal and directory
    └── settings.html          # Permanent ITDC info, bank settings, and MySQL tester
```

---

## 🚀 How to Run the Website

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the Application
```bash
python app.py
```
Open your web browser and navigate to:
```
http://127.0.0.1:5000
```

### 3. Run the Automated Tests
```bash
python test_app.py
```
All 6 tests verify:
- Permanent ITDC company details
- Dashboard & page rendering
- Intra-state GST calculations (CGST + SGST)
- Inter-state GST calculations (IGST)
- Editing quotations and real-time recalculations
- PDF generation and confirming **IMPORTANT NOTES is 100% absent** from Page 2.

---

## 🗄️ Database Setup (MySQL)

A complete database creation script is provided in `schema.sql`.

To import directly into MySQL:
```bash
mysql -u root -p < schema.sql
```
Or configure your MySQL credentials directly in the **Company Settings** page (`/settings`) on the website to connect instantly!

