import os
from xml.sax.saxutils import escape
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from utils import format_inr, amount_to_words

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Register TTF font for native Unicode ₹ Rupee support (Windows Segoe UI, or bundled DejaVuSans on Linux)
FONT_REGULAR = "Helvetica"
FONT_BOLD = "Helvetica-Bold"
FONT_ITALIC = "Helvetica-Oblique"

try:
    segoe_path = 'C:/Windows/Fonts/segoeui.ttf'
    segoe_bold_path = 'C:/Windows/Fonts/segoeuib.ttf'
    segoe_italic_path = 'C:/Windows/Fonts/segoeuii.ttf'
    dejavu_path = os.path.join(BASE_DIR, 'static', 'fonts', 'DejaVuSans.ttf')
    dejavu_bold_path = os.path.join(BASE_DIR, 'static', 'fonts', 'DejaVuSans-Bold.ttf')
    dejavu_italic_path = os.path.join(BASE_DIR, 'static', 'fonts', 'DejaVuSans-Oblique.ttf')

    if os.path.exists(segoe_path) and os.path.exists(segoe_bold_path):
        pdfmetrics.registerFont(TTFont('SegoeUI', segoe_path))
        pdfmetrics.registerFont(TTFont('SegoeUI-Bold', segoe_bold_path))
        if os.path.exists(segoe_italic_path):
            pdfmetrics.registerFont(TTFont('SegoeUI-Italic', segoe_italic_path))
        FONT_REGULAR = "SegoeUI"
        FONT_BOLD = "SegoeUI-Bold"
        FONT_ITALIC = "SegoeUI-Italic" if os.path.exists(segoe_italic_path) else "SegoeUI"
    elif os.path.exists(dejavu_path) and os.path.exists(dejavu_bold_path):
        pdfmetrics.registerFont(TTFont('DejaVuSans', dejavu_path))
        pdfmetrics.registerFont(TTFont('DejaVuSans-Bold', dejavu_bold_path))
        if os.path.exists(dejavu_italic_path):
            pdfmetrics.registerFont(TTFont('DejaVuSans-Oblique', dejavu_italic_path))
        FONT_REGULAR = "DejaVuSans"
        FONT_BOLD = "DejaVuSans-Bold"
        FONT_ITALIC = "DejaVuSans-Oblique" if os.path.exists(dejavu_italic_path) else "DejaVuSans"
except Exception as e:
    print(f"[PDF Notice] Font registration notice: {e}")

# Corporate Navy Theme Palette matching Achme design reference
COLOR_NAVY_DARK = colors.HexColor('#07193b')      # Deepest navy
COLOR_NAVY_PRIMARY = colors.HexColor('#0b2c6d')   # Primary corporate navy
COLOR_NAVY_LIGHT = colors.HexColor('#1e40af')     # Accent royal blue
COLOR_BORDER = colors.HexColor('#4a6baf')         # Rounded box border (Achme style steel blue)
COLOR_BORDER_LIGHT = colors.HexColor('#cbd5e1')   # Table row border
COLOR_TEXT_DARK = colors.HexColor('#0f172a')      # Main dark text
COLOR_TEXT_MUTED = colors.HexColor('#334155')     # Muted body text
COLOR_GREEN = colors.HexColor('#166534')          # Total GST highlight
COLOR_BG_LIGHT = colors.HexColor('#f8fafc')       # Card / header subtle background


def draw_rounded_box(c, x, y, width, height, radius=8, stroke_color=COLOR_BORDER, fill_color=None, stroke_width=0.8):
    """Draws a crisp rounded rectangle on the canvas."""
    c.saveState()
    c.setLineWidth(stroke_width)
    c.setStrokeColor(stroke_color)
    if fill_color:
        c.setFillColor(fill_color)
        c.roundRect(x, y, width, height, radius, fill=1, stroke=1)
    else:
        c.roundRect(x, y, width, height, radius, fill=0, stroke=1)
    c.restoreState()


def draw_top_accent_bar(c, width, height):
    """Draws the solid corporate navy accent bar at the very top edge of each page."""
    c.saveState()
    c.setFillColor(COLOR_NAVY_PRIMARY)
    c.rect(0, height - 7, width, 7, fill=1, stroke=0)
    c.restoreState()


def draw_page_watermark(c, width, height, opacity=0.065):
    """
    Draws the official ITDC logo as a subtle watermark at the exact centre of the page
    behind all text, tables, and other content with opacity between 5% and 8%.
    """
    for candidate in (
        os.path.join(BASE_DIR, 'static', 'img', 'itdc_watermark.png'),
        os.path.join(BASE_DIR, 'static', 'img', 'itdc_logo_round.png'),
        os.path.join(BASE_DIR, 'static', 'img', 'itdc_logo.jpg'),
    ):
        if os.path.exists(candidate):
            wm_path = candidate
            break
    else:
        wm_path = None

    if wm_path and os.path.exists(wm_path):
        c.saveState()
        c.setFillAlpha(opacity)
        wm_size = 320
        wm_x = (width - wm_size) / 2
        wm_y = (height - wm_size) / 2
        c.drawImage(wm_path, wm_x, wm_y, width=wm_size, height=wm_size, preserveAspectRatio=True, mask='auto')
        c.restoreState()


def draw_header(c, quotation, company, width, height, page_num=1):
    """Draws the corporate header matching the Achme design reference."""
    # 0. Watermark at exact centre of every PDF page (behind all text and tables)
    draw_page_watermark(c, width, height, opacity=0.065)
    
    # 1. Top accent bar
    draw_top_accent_bar(c, width, height)
    
    # 2. Left side: ITDC Official Branding
    raw_logo = getattr(company, 'logo_path', 'static/img/itdc_logo_round.png') or 'static/img/itdc_logo_round.png'
    logo_path = raw_logo if os.path.exists(raw_logo) else os.path.join(BASE_DIR, raw_logo)
    if not os.path.exists(logo_path):
        for candidate in (
            os.path.join(BASE_DIR, 'static', 'img', 'itdc_logo_round.png'),
            os.path.join(BASE_DIR, 'static', 'img', 'itdc_logo.jpg'),
        ):
            if os.path.exists(candidate):
                logo_path = candidate
                break
            
    if os.path.exists(logo_path):
        c.drawImage(logo_path, 28, height - 76, width=50, height=50, preserveAspectRatio=True, mask='auto')
        
        c.setFillColor(COLOR_NAVY_PRIMARY)
        c.setFont(FONT_BOLD, 22)
        c.drawString(86, height - 47, getattr(company, 'company_name', 'ITDC'))
        
        c.setFillColor(COLOR_NAVY_LIGHT)
        c.setFont(FONT_BOLD, 8.2)
        c.drawString(86, height - 60, "INFORMATION TECHNOLOGY")
        c.drawString(86, height - 70, "DISTRIBUTION COMPANY")
    else:
        c.setFillColor(COLOR_NAVY_PRIMARY)
        c.setFont(FONT_BOLD, 22)
        c.drawString(28, height - 52, getattr(company, 'company_name', 'ITDC'))
        c.setFont(FONT_REGULAR, 9)
        c.drawString(28, height - 66, getattr(company, 'full_name', 'Information Technology Distribution Company'))

    # 3. Right side: QUOTATION title
    c.setFillColor(COLOR_NAVY_PRIMARY)
    c.setFont(FONT_BOLD, 22)
    c.drawRightString(width - 28, height - 45, "QUOTATION")
    
    # 4. Doc No & Date Rounded Badge
    badge_w = 212
    badge_h = 25
    badge_x = width - 28 - badge_w
    badge_y = height - 77
    
    draw_rounded_box(c, badge_x, badge_y, badge_w, badge_h, radius=6, stroke_color=COLOR_BORDER, fill_color=COLOR_BG_LIGHT, stroke_width=0.8)
    
    c.setFont(FONT_BOLD, 8.5)
    c.setFillColor(COLOR_TEXT_MUTED)
    doc_label = "Doc No: "
    doc_val = quotation.quotation_no
    date_label = "Date: "
    date_val = quotation.quotation_date
    
    c.drawString(badge_x + 10, badge_y + 8.5, doc_label)
    c.setFont(FONT_BOLD, 8.5)
    c.setFillColor(COLOR_NAVY_PRIMARY)
    c.drawString(badge_x + 10 + c.stringWidth(doc_label, FONT_BOLD, 8.5), badge_y + 8.5, doc_val)
    
    c.setFont(FONT_BOLD, 8.5)
    c.setFillColor(COLOR_TEXT_MUTED)
    c.drawString(badge_x + 120, badge_y + 8.5, date_label)
    c.setFont(FONT_REGULAR, 8.5)
    c.setFillColor(COLOR_TEXT_DARK)
    c.drawString(badge_x + 120 + c.stringWidth(date_label, FONT_BOLD, 8.5), badge_y + 8.5, date_val)

    # 5. Solid corporate navy separator bar below header (matching Achme design reference)
    c.saveState()
    c.setFillColor(COLOR_NAVY_PRIMARY)
    c.rect(28, height - 88, width - 56, 3, fill=1, stroke=0)
    c.restoreState()


def draw_table_header(c, table_x, table_top, table_w, header_h=24):
    """Draws the product table header row and bottom divider."""
    headers = [
        ("S.NO", table_x + 13, "center"),
        ("DESCRIPTION", table_x + 36, "left"),
        ("QTY", table_x + 307, "center"),
        ("UNIT PRICE", table_x + 385, "right"),
        ("UOM", table_x + 410, "center"),
        ("GST%", table_x + 445.5, "center"),
        ("TOTAL VALUE", table_x + 531, "right")
    ]

    c.setFont(FONT_BOLD, 7.5)
    c.setFillColor(COLOR_NAVY_PRIMARY)
    for title, hx, align in headers:
        if align == "center":
            c.drawCentredString(hx, table_top - 16, title)
        elif align == "right":
            c.drawRightString(hx, table_top - 16, title)
        else:
            c.drawString(hx, table_top - 16, title)

    c.saveState()
    c.setStrokeColor(COLOR_BORDER_LIGHT)
    c.setLineWidth(0.6)
    c.line(table_x, table_top - header_h, table_x + table_w, table_top - header_h)
    c.restoreState()


def measure_terms_and_financials(quotation, col_w_p2, terms_list, desc_sub_style):
    """Pre-measures Terms & Conditions and Financial Summary to size the row dynamically."""
    if terms_list:
        terms = [t.term_text if hasattr(t, 'term_text') else str(t) for t in terms_list]
    elif quotation.terms:
        terms = [t.term_text for t in quotation.terms]
    else:
        terms = [
            "Prices quoted are inclusive of Sales and Service Tax.",
            f"Project Period: {quotation.delivery_period or '1 Week from Purchase Order date'}",
            f"Quote valid for {quotation.validity_days or 2} days from quotation date.",
            f"Payment Terms: {quotation.payment_terms or '100% Advance'}",
            f"Warranty: {quotation.warranty or 'OEM Warranty'}"
        ]

    terms_paragraphs = []
    terms_body_h = 0
    for t in terms:
        term_p = Paragraph(escape(str(t)).replace('\n', '<br/>'), desc_sub_style)
        _, th = term_p.wrap(col_w_p2 - 38, 120)
        terms_paragraphs.append((term_p, th))
        terms_body_h += (th + 10)
    terms_needed_h = 37 + terms_body_h

    words_text = quotation.amount_in_words or amount_to_words(quotation.grand_total)
    words_p = Paragraph(f"<b>Amount in Words:</b> <i>{escape(str(words_text))}</i>", desc_sub_style)
    _, wh = words_p.wrap(col_w_p2 - 28, 80)

    tax_block_h = 20 if quotation.is_interstate else 39
    fin_needed_h = 22 + 20 + tax_block_h + 12 + 22 + 13 + 15 - 8 + wh + 14

    min_sec_h = max(175, terms_needed_h, fin_needed_h)
    return terms_paragraphs, words_p, wh, min_sec_h


def draw_terms_and_financials(c, quotation, left_x, right_x, top_y, col_w_p2, sec_h, terms_paragraphs, words_p, words_h):
    """Draws the Terms & Conditions box (left) and Financial Summary box (right)."""
    bottom_y = top_y - sec_h

    # Left Column: Terms & Conditions
    draw_rounded_box(c, left_x, bottom_y, col_w_p2, sec_h, radius=8, stroke_color=COLOR_BORDER, fill_color=None, stroke_width=0.8)

    c.setFillColor(COLOR_NAVY_PRIMARY)
    c.setFont(FONT_BOLD, 10)
    c.drawString(left_x + 14, top_y - 19, "TERMS & CONDITIONS")

    c.saveState()
    c.setStrokeColor(COLOR_BORDER_LIGHT)
    c.setLineWidth(0.6)
    c.line(left_x + 14, top_y - 27, left_x + col_w_p2 - 14, top_y - 27)
    c.restoreState()

    term_cur_y = top_y - 43
    for term_p, th in terms_paragraphs:
        c.setFillColor(COLOR_NAVY_LIGHT)
        c.circle(left_x + 18, term_cur_y + 3, 2.2, fill=1, stroke=0)
        term_p.drawOn(c, left_x + 26, term_cur_y - th + 8)
        term_cur_y -= (th + 10)

    # Right Column: Financial Summary
    draw_rounded_box(c, right_x, bottom_y, col_w_p2, sec_h, radius=8, stroke_color=COLOR_BORDER, fill_color=None, stroke_width=0.8)

    fin_y = top_y - 22

    def draw_fin_row(label, val_str, bold=False, color=COLOR_TEXT_DARK, font_size=8.5):
        c.setFont(FONT_BOLD if bold else FONT_REGULAR, font_size)
        c.setFillColor(color)
        c.drawString(right_x + 14, fin_y, label)
        c.drawRightString(right_x + col_w_p2 - 14, fin_y, val_str)

    draw_fin_row("Subtotal", f"₹ {format_inr(quotation.subtotal, auto_decimals=True)}", bold=False, font_size=9)
    fin_y -= 20

    if quotation.is_interstate:
        draw_fin_row("IGST 18%", f"₹ {format_inr(quotation.igst_amount, 2)}", bold=False, font_size=9)
        fin_y -= 20
    else:
        cgst_rate_str = f" {quotation.cgst_rate:.0f}%" if hasattr(quotation, 'cgst_rate') and quotation.cgst_rate else ""
        sgst_rate_str = f" {quotation.sgst_rate:.0f}%" if hasattr(quotation, 'sgst_rate') and quotation.sgst_rate else ""
        draw_fin_row(f"CGST{cgst_rate_str}", f"₹ {format_inr(quotation.cgst_amount, 2)}", bold=False, font_size=9)
        fin_y -= 19
        draw_fin_row(f"SGST{sgst_rate_str}", f"₹ {format_inr(quotation.sgst_amount, 2)}", bold=False, font_size=9)
        fin_y -= 20

    draw_fin_row("Total GST", f"₹ {format_inr(quotation.total_gst, 2)}", bold=True, color=COLOR_GREEN, font_size=9.5)
    fin_y -= 12

    c.saveState()
    c.setStrokeColor(COLOR_BORDER_LIGHT)
    c.setLineWidth(0.8)
    c.line(right_x + 12, fin_y, right_x + col_w_p2 - 12, fin_y)
    c.restoreState()
    fin_y -= 22

    c.saveState()
    c.setFillColor(colors.HexColor('#f1f5f9'))
    c.roundRect(right_x + 8, fin_y - 7, col_w_p2 - 16, 24, 4, fill=1, stroke=0)
    c.restoreState()

    draw_fin_row("GRAND TOTAL", f"₹ {format_inr(quotation.grand_total, 2)}", bold=True, color=COLOR_NAVY_DARK, font_size=11)
    fin_y -= 13

    c.saveState()
    c.setStrokeColor(COLOR_BORDER_LIGHT)
    c.setLineWidth(0.8)
    c.line(right_x + 12, fin_y, right_x + col_w_p2 - 12, fin_y)
    c.restoreState()
    fin_y -= 15

    words_p.drawOn(c, right_x + 14, fin_y - words_h + 8)
    return bottom_y


def draw_bank_and_signatory(c, company, bank, left_x, table_w, p2_gap, top_y, mid_sec_h):
    """Draws the Bank Details box (left) and Authorized Signatory box (right)."""
    mid_sec_bottom = top_y - mid_sec_h
    bank_w = 320

    draw_rounded_box(c, left_x, mid_sec_bottom, bank_w, mid_sec_h, radius=8, stroke_color=COLOR_BORDER, fill_color=None, stroke_width=0.8)

    c.setFillColor(COLOR_NAVY_PRIMARY)
    c.setFont(FONT_BOLD, 10)
    c.drawString(left_x + 16, top_y - 18, "BANK DETAILS")

    c.saveState()
    c.setStrokeColor(COLOR_BORDER_LIGHT)
    c.setLineWidth(0.6)
    c.line(left_x + 16, top_y - 26, left_x + bank_w - 16, top_y - 26)
    c.restoreState()

    if bank and bank.is_active and bank.bank_name:
        bank_fields = [
            ("Company", bank.company_name or company.company_name),
            ("Bank", bank.bank_name),
            ("Account No", bank.account_number or "N/A"),
            ("IFSC Code", bank.ifsc_code or "N/A"),
            ("Branch", bank.branch_name or "N/A"),
            ("Account Type", bank.account_type or "Current Account")
        ]
        by = top_y - 42
        for lbl, val in bank_fields:
            c.setFont(FONT_BOLD, 8.2)
            c.setFillColor(COLOR_TEXT_MUTED)
            c.drawString(left_x + 18, by, f"{lbl}:")
            c.setFont(FONT_BOLD if lbl in ["Account No", "Bank"] else FONT_REGULAR, 8.2)
            c.setFillColor(COLOR_TEXT_DARK)
            c.drawString(left_x + 102, by, val)
            by -= 18
    else:
        placeholder_rows = [
            ("Company", f"{company.company_name} ({company.full_name})"),
            ("Bank", "[Official Bank Details Pending Configuration]"),
            ("Account", "[Configure bank details in Company Settings]"),
            ("IFSC", "[Pending Update]"),
            ("Branch", company.city),
        ]
        by = top_y - 42
        for lbl, val in placeholder_rows:
            c.setFont(FONT_BOLD, 8.2)
            c.setFillColor(COLOR_TEXT_MUTED)
            c.drawString(left_x + 18, by, f"{lbl}:")
            c.setFont(FONT_REGULAR, 8.2)
            c.setFillColor(COLOR_TEXT_DARK)
            c.drawString(left_x + 102, by, val)
            by -= 18

        c.setFont(FONT_ITALIC, 7.5)
        c.setFillColor(colors.HexColor('#64748b'))
        c.drawString(left_x + 18, by - 2, "* Actual bank details will appear automatically once configured in Settings.")

    # Right part: Authorized Signatory Box
    sig_w = table_w - bank_w - p2_gap
    sig_x = left_x + bank_w + p2_gap
    draw_rounded_box(c, sig_x, mid_sec_bottom, sig_w, mid_sec_h, radius=8, stroke_color=COLOR_BORDER, fill_color=None, stroke_width=0.8)

    c.setFillColor(COLOR_NAVY_PRIMARY)
    c.setFont(FONT_BOLD, 9.5)
    c.drawString(sig_x + 14, top_y - 18, f"FOR {company.company_name}")
    c.setFont(FONT_REGULAR, 7.5)
    c.setFillColor(COLOR_TEXT_MUTED)
    c.drawString(sig_x + 14, top_y - 30, company.full_name)

    stamp_bottom = mid_sec_bottom + 32
    stamp_h = max(62, mid_sec_h - 74)
    c.saveState()
    c.setStrokeColor(COLOR_BORDER_LIGHT)
    c.setLineWidth(0.6)
    c.setDash(2, 2)
    c.rect(sig_x + 14, stamp_bottom, sig_w - 28, stamp_h, fill=0, stroke=1)
    c.restoreState()

    c.setFont(FONT_ITALIC, 7.5)
    c.setFillColor(colors.HexColor('#94a3b8'))
    c.drawCentredString(sig_x + (sig_w / 2), stamp_bottom + (stamp_h / 2) - 3, "[ Authorized Signature & Stamp ]")

    c.setFont(FONT_BOLD, 8.5)
    c.setFillColor(COLOR_TEXT_DARK)
    c.drawCentredString(sig_x + (sig_w / 2), mid_sec_bottom + 14, "Authorized Signatory")

    return mid_sec_bottom


def draw_executive_bar(c, quotation, company, left_x, table_w, top_y, exec_h=28):
    """Draws the executive/sales contact bar."""
    exec_bottom = top_y - exec_h
    draw_rounded_box(c, left_x, exec_bottom, table_w, exec_h, radius=6, stroke_color=COLOR_BORDER, fill_color=COLOR_BG_LIGHT, stroke_width=0.8)

    c.setFont(FONT_BOLD, 8.2)
    c.setFillColor(COLOR_NAVY_PRIMARY)

    has_exec = bool(quotation.executive_name and quotation.executive_name.strip())
    if has_exec:
        ex_text1 = f"Representative: {quotation.executive_name.strip()}"
        ex_phone = quotation.executive_phone or company.phone1
        ex_email = quotation.executive_email or company.email
    else:
        ex_text1 = "Authorized Sales & Support"
        ex_phone = f"{company.phone1} / {company.phone2}"
        ex_email = company.email

    ex_text2 = f"PH: +91 {ex_phone}"
    ex_text3 = f"Email: {ex_email}"

    text_y = exec_bottom + (exec_h / 2) - 3
    c.drawCentredString(left_x + 110, text_y, ex_text1)
    c.drawCentredString(left_x + 280, text_y, ex_text2)
    c.drawCentredString(left_x + 440, text_y, ex_text3)
    return exec_bottom


def draw_footer(c, company, left_x, table_w, top_y, foot_h=62):
    """Draws the Registered Office footer."""
    foot_bottom = top_y - foot_h
    draw_rounded_box(c, left_x, foot_bottom, table_w, foot_h, radius=6, stroke_color=COLOR_BORDER, fill_color=None, stroke_width=0.8)

    c.setFont(FONT_BOLD, 9)
    c.setFillColor(COLOR_NAVY_PRIMARY)
    c.drawString(left_x + 14, top_y - 16, "REGISTERED OFFICE")

    c.setFont(FONT_REGULAR, 7.8)
    c.setFillColor(COLOR_TEXT_MUTED)
    f_line1 = f"{company.address_line1}, {company.address_line2}, {company.city} – {company.pincode}, {company.state}, India"
    f_line2 = f"State Code: {company.state_code} (Tamil Nadu)  |  GSTIN: {company.gstin}  |  Country: India"
    f_line3 = f"Contact: {company.email}  |  Phone: +91 {company.phone1}, +91 {company.phone2}"
    c.drawString(left_x + 14, top_y - 30, f_line1)
    c.drawString(left_x + 14, top_y - 42, f_line2)
    c.drawString(left_x + 14, top_y - 54, f_line3)
    return foot_bottom


def generate_quotation_pdf(quotation, company, bank=None, terms_list=None, output_path=None):
    """
    Generates a professional A4 Quotation PDF with ITDC branding, automatically
    flowing sections according to the number of line items so no empty space is wasted.
    Completely omits IMPORTANT NOTES.
    """
    page_w, page_h = A4
    if not output_path:
        output_path = f"quotation_{quotation.quotation_no}.pdf"
        
    c = canvas.Canvas(output_path, pagesize=A4)
    
    desc_style = ParagraphStyle(
        'ProductDesc',
        fontName=FONT_BOLD,
        fontSize=7.8,
        leading=10.0,
        textColor=COLOR_TEXT_DARK
    )
    
    desc_sub_style = ParagraphStyle(
        'ProductDescSub',
        fontName=FONT_REGULAR,
        fontSize=7.8,
        leading=10.0,
        textColor=COLOR_TEXT_MUTED
    )

    bottom_margin = 26
    page_num = 1

    # =========================================================================
    # PAGE 1: Header, FROM, BILLED TO, Product Table
    # =========================================================================
    draw_header(c, quotation, company, page_w, page_h, page_num=page_num)
    
    # --- FROM and BILLED TO Boxes ---
    box_w = 264
    box_h = 124
    box_y = page_h - 224
    from_x = 28
    billed_x = page_w - 28 - box_w
    
    # 1. FROM Box (Permanent ITDC Details)
    draw_rounded_box(c, from_x, box_y, box_w, box_h, radius=8, stroke_color=COLOR_BORDER, fill_color=None, stroke_width=0.8)
    
    c.setFillColor(COLOR_NAVY_LIGHT)
    c.setFont(FONT_BOLD, 9.5)
    c.drawString(from_x + 14, box_y + box_h - 18, "FROM")
    
    c.setFillColor(COLOR_TEXT_DARK)
    c.setFont(FONT_BOLD, 10)
    c.drawString(from_x + 14, box_y + box_h - 33, company.full_name)
    
    c.setFont(FONT_BOLD, 8.2)
    c.setFillColor(COLOR_TEXT_MUTED)
    c.drawString(from_x + 14, box_y + box_h - 46, f"GSTIN: {company.gstin}")
    
    c.setFont(FONT_REGULAR, 7.8)
    line1 = f"{company.address_line1}, {company.address_line2},"
    line2 = f"{company.city} – {company.pincode}, {company.state}, {company.country}"
    line3 = f"State Code: {company.state_code}"
    c.drawString(from_x + 14, box_y + box_h - 59, line1)
    c.drawString(from_x + 14, box_y + box_h - 70, line2)
    c.drawString(from_x + 14, box_y + box_h - 81, line3)
    
    c.setFont(FONT_BOLD, 7.8)
    c.setFillColor(COLOR_TEXT_DARK)
    c.drawString(from_x + 14, box_y + box_h - 96, "Ph:")
    c.setFont(FONT_REGULAR, 7.8)
    c.setFillColor(COLOR_TEXT_MUTED)
    c.drawString(from_x + 36, box_y + box_h - 96, f"+91 {company.phone1}  |  +91 {company.phone2}")
    
    c.setFont(FONT_BOLD, 7.8)
    c.setFillColor(COLOR_TEXT_DARK)
    c.drawString(from_x + 14, box_y + box_h - 108, "Email:")
    c.setFont(FONT_REGULAR, 7.8)
    c.setFillColor(COLOR_TEXT_MUTED)
    c.drawString(from_x + 46, box_y + box_h - 108, company.email)

    # 2. BILLED TO Box (Customer Details)
    draw_rounded_box(c, billed_x, box_y, box_w, box_h, radius=8, stroke_color=COLOR_BORDER, fill_color=None, stroke_width=0.8)
    
    c.setFillColor(COLOR_NAVY_LIGHT)
    c.setFont(FONT_BOLD, 9.5)
    c.drawString(billed_x + 14, box_y + box_h - 18, "BILLED TO")
    
    c.setFillColor(COLOR_TEXT_DARK)
    c.setFont(FONT_BOLD, 10)
    c.drawString(billed_x + 14, box_y + box_h - 33, quotation.customer_name[:38])
    
    c.setFont(FONT_REGULAR, 7.8)
    c.setFillColor(COLOR_TEXT_MUTED)
    addr_lines = [line.strip() for line in quotation.billing_address.split('\n') if line.strip()]
    if not addr_lines:
        addr_lines = [quotation.billing_address]
    cur_y = box_y + box_h - 46
    for addr_l in addr_lines[:2]:
        c.drawString(billed_x + 14, cur_y, addr_l[:52])
        cur_y -= 11
        
    c.drawString(billed_x + 14, cur_y, f"{quotation.customer_state}, India (State Code: {quotation.customer_state_code})")
    cur_y -= 12
    
    if quotation.customer_gstin:
        c.setFont(FONT_BOLD, 7.8)
        c.setFillColor(COLOR_TEXT_DARK)
        c.drawString(billed_x + 14, cur_y, "GSTIN:")
        c.setFont(FONT_REGULAR, 7.8)
        c.setFillColor(COLOR_TEXT_MUTED)
        c.drawString(billed_x + 48, cur_y, quotation.customer_gstin)
        cur_y -= 11
        
    c.setFont(FONT_BOLD, 7.8)
    c.setFillColor(COLOR_TEXT_DARK)
    c.drawString(billed_x + 14, cur_y, "Ph:")
    c.setFont(FONT_REGULAR, 7.8)
    c.setFillColor(COLOR_TEXT_MUTED)
    c.drawString(billed_x + 36, cur_y, quotation.customer_phone or "N/A")
    
    if quotation.customer_email:
        cur_y -= 11
        c.setFont(FONT_BOLD, 7.8)
        c.setFillColor(COLOR_TEXT_DARK)
        c.drawString(billed_x + 14, cur_y, "Email:")
        c.setFont(FONT_REGULAR, 7.8)
        c.setFillColor(COLOR_TEXT_MUTED)
        c.drawString(billed_x + 46, cur_y, quotation.customer_email)

    # --- Product Table ---
    table_x = 28
    table_w = page_w - 56  # 539 pt
    page_table_top = box_y - 14
    header_h = 24

    draw_table_header(c, table_x, page_table_top, table_w, header_h=header_h)

    current_y = page_table_top - header_h
    items = quotation.items or []

    for idx, item in enumerate(items, start=1):
        p = Paragraph(escape(str(item.description)).replace('\n', '<br/>'), desc_style)
        _, ph = p.wrap(249, 120)
        row_h = max(ph + 13, 26)

        # If row overflows current page, close table box and continue on next page
        if current_y - row_h < bottom_margin + 8:
            draw_rounded_box(c, table_x, current_y, table_w, page_table_top - current_y, radius=8, stroke_color=COLOR_BORDER, fill_color=None, stroke_width=0.8)
            c.showPage()
            page_num += 1
            draw_header(c, quotation, company, page_w, page_h, page_num=page_num)
            page_table_top = page_h - 100
            draw_table_header(c, table_x, page_table_top, table_w, header_h=header_h)
            current_y = page_table_top - header_h

        row_bottom = current_y - row_h

        # Row divider line
        if idx < len(items):
            c.saveState()
            c.setStrokeColor(COLOR_BORDER_LIGHT)
            c.setLineWidth(0.5)
            c.line(table_x, row_bottom, table_x + table_w, row_bottom)
            c.restoreState()

        # S.No (centered)
        c.setFont(FONT_REGULAR, 7.8)
        c.setFillColor(COLOR_TEXT_DARK)
        c.drawCentredString(table_x + 13, current_y - 15, str(item.serial_no or idx))

        # Description (left-aligned with margin)
        p.drawOn(c, table_x + 36, current_y - ph - 5)

        # QTY (centered)
        qty_str = f"{item.quantity:g}" if hasattr(item, 'quantity') else str(item.quantity)
        c.drawCentredString(table_x + 307, current_y - 15, qty_str)

        # Unit Price (right-aligned)
        c.drawRightString(table_x + 385, current_y - 15, format_inr(item.unit_price, auto_decimals=True))

        # UOM (centered)
        c.drawCentredString(table_x + 410, current_y - 15, item.uom or "Nos")

        # GST% (centered)
        c.drawCentredString(table_x + 445.5, current_y - 15, f"{item.gst_rate:.2f}%")

        # Total Value (Bold right-aligned)
        c.setFont(FONT_BOLD, 7.8)
        c.drawRightString(table_x + 531, current_y - 15, format_inr(item.total_value, auto_decimals=True))

        current_y = row_bottom

    # Enclosing border for product table on the final table page
    table_total_h = page_table_top - current_y
    draw_rounded_box(c, table_x, current_y, table_w, table_total_h, radius=8, stroke_color=COLOR_BORDER, fill_color=None, stroke_width=0.8)

    # =========================================================================
    # AUTOMATIC SPACE-FILLING FLOW FOR REMAINING SECTIONS
    # =========================================================================
    col_w_p2 = 263
    p2_gap = 13
    left_x = 28
    right_x = left_x + col_w_p2 + p2_gap

    terms_paragraphs, words_p, words_h, min_sec_h = measure_terms_and_financials(
        quotation, col_w_p2, terms_list, desc_sub_style
    )
    mid_sec_h = 152
    exec_h = 28
    foot_h = 62
    gap = 12

    all_blocks_h = gap + min_sec_h + gap + mid_sec_h + gap + exec_h + gap + foot_h
    remaining_blocks_h = mid_sec_h + gap + exec_h + gap + foot_h
    avail_h = current_y - bottom_margin

    if avail_h >= all_blocks_h:
        # Everything fits on the current page! Gently distribute slack up to 90pt so the page fills cleanly.
        slack = min(avail_h - all_blocks_h, 90)
        extra_gap = min(slack * 0.20 / 4, 6)
        extra_sec = slack * 0.45
        extra_mid = slack - (extra_gap * 4) - extra_sec

        g1 = gap + extra_gap
        g2 = gap + extra_gap
        g3 = gap + extra_gap
        g4 = gap + extra_gap
        sec_h = min_sec_h + extra_sec
        final_mid_h = mid_sec_h + extra_mid

        cur_top = current_y - g1
        cur_bottom = draw_terms_and_financials(
            c, quotation, left_x, right_x, cur_top, col_w_p2, sec_h, terms_paragraphs, words_p, words_h
        )
        cur_top = cur_bottom - g2
        cur_bottom = draw_bank_and_signatory(
            c, company, bank, left_x, table_w, p2_gap, cur_top, final_mid_h
        )
        cur_top = cur_bottom - g3
        cur_bottom = draw_executive_bar(c, quotation, company, left_x, table_w, cur_top, exec_h=exec_h)
        cur_top = cur_bottom - g4
        draw_footer(c, company, left_x, table_w, cur_top, foot_h=foot_h)

    elif avail_h >= (gap + min_sec_h):
        # Terms & Financial Summary fit right below the table on this page; Bank + Signatory + Exec + Footer go to next page
        cur_top = current_y - gap
        sec_slack = min(avail_h - (gap + min_sec_h), 45)
        draw_terms_and_financials(
            c, quotation, left_x, right_x, cur_top, col_w_p2, min_sec_h + sec_slack, terms_paragraphs, words_p, words_h
        )

        c.showPage()
        page_num += 1
        draw_header(c, quotation, company, page_w, page_h, page_num=page_num)

        next_top = page_h - 100
        cur_bottom = draw_bank_and_signatory(
            c, company, bank, left_x, table_w, p2_gap, next_top, 180
        )
        cur_top = cur_bottom - 16
        cur_bottom = draw_executive_bar(c, quotation, company, left_x, table_w, cur_top, exec_h=30)
        cur_top = cur_bottom - 16
        draw_footer(c, company, left_x, table_w, cur_top, foot_h=64)

    else:
        # Table reached near the bottom of the page; place all post-table sections on the next page
        c.showPage()
        page_num += 1
        draw_header(c, quotation, company, page_w, page_h, page_num=page_num)

        next_top = page_h - 100
        next_avail = next_top - bottom_margin
        if next_avail >= (min_sec_h + gap + remaining_blocks_h):
            cur_bottom = draw_terms_and_financials(
                c, quotation, left_x, right_x, next_top, col_w_p2, max(min_sec_h, 200), terms_paragraphs, words_p, words_h
            )
            cur_top = cur_bottom - 16
            cur_bottom = draw_bank_and_signatory(
                c, company, bank, left_x, table_w, p2_gap, cur_top, 175
            )
            cur_top = cur_bottom - 16
            cur_bottom = draw_executive_bar(c, quotation, company, left_x, table_w, cur_top, exec_h=30)
            cur_top = cur_bottom - 16
            draw_footer(c, company, left_x, table_w, cur_top, foot_h=64)
        else:
            cur_bottom = draw_terms_and_financials(
                c, quotation, left_x, right_x, next_top, col_w_p2, min_sec_h, terms_paragraphs, words_p, words_h
            )
            c.showPage()
            page_num += 1
            draw_header(c, quotation, company, page_w, page_h, page_num=page_num)
            next_top = page_h - 100
            cur_bottom = draw_bank_and_signatory(
                c, company, bank, left_x, table_w, p2_gap, next_top, 180
            )
            cur_top = cur_bottom - 16
            cur_bottom = draw_executive_bar(c, quotation, company, left_x, table_w, cur_top, exec_h=30)
            cur_top = cur_bottom - 16
            draw_footer(c, company, left_x, table_w, cur_top, foot_h=64)

    c.save()
    return output_path
