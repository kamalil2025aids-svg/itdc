import math
from datetime import datetime

INDIAN_STATES = {
    "01": "Jammu and Kashmir",
    "02": "Himachal Pradesh",
    "03": "Punjab",
    "04": "Chandigarh",
    "05": "Uttarakhand",
    "06": "Haryana",
    "07": "Delhi",
    "08": "Rajasthan",
    "09": "Uttar Pradesh",
    "10": "Bihar",
    "11": "Sikkim",
    "12": "Arunachal Pradesh",
    "13": "Nagaland",
    "14": "Manipur",
    "15": "Mizoram",
    "16": "Tripura",
    "17": "Meghalaya",
    "18": "Assam",
    "19": "West Bengal",
    "20": "Jharkhand",
    "21": "Odisha",
    "22": "Chhattisgarh",
    "23": "Madhya Pradesh",
    "24": "Gujarat",
    "26": "Dadra & Nagar Haveli and Daman & Diu",
    "27": "Maharashtra",
    "29": "Karnataka",
    "30": "Goa",
    "31": "Lakshadweep",
    "32": "Kerala",
    "33": "Tamil Nadu",
    "34": "Puducherry",
    "35": "Andaman & Nicobar Islands",
    "36": "Telangana",
    "37": "Andhra Pradesh",
    "38": "Ladakh"
}

ONES = ['', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine',
        'Ten', 'Eleven', 'Twelve', 'Thirteen', 'Fourteen', 'Fifteen', 'Sixteen',
        'Seventeen', 'Eighteen', 'Nineteen']
TENS = ['', '', 'Twenty', 'Thirty', 'Forty', 'Fifty', 'Sixty', 'Seventy', 'Eighty', 'Ninety']

def _two_digits_to_words(n: int) -> str:
    if n < 20:
        return ONES[n]
    return (TENS[n // 10] + (' ' + ONES[n % 10] if n % 10 else '')).strip()

def _three_digits_to_words(n: int) -> str:
    hundred = n // 100
    rem = n % 100
    res = ''
    if hundred > 0:
        res += ONES[hundred] + ' Hundred'
    if rem > 0:
        if res:
            res += ' '
        res += _two_digits_to_words(rem)
    return res

def amount_to_words(amount: float) -> str:
    """Converts a float amount into Indian currency in words."""
    if amount is None or amount == 0:
        return "Zero Rupees Only"
    
    val = round(float(amount), 2)
    rupees = int(val)
    paise = int(round((val - rupees) * 100))
    
    if rupees == 0 and paise == 0:
        return "Zero Rupees Only"
    
    parts = []
    
    if rupees > 0:
        n = rupees
        crore = n // 10000000
        n %= 10000000
        lakh = n // 100000
        n %= 100000
        thousand = n // 1000
        n %= 1000
        hundred = n
        
        if crore > 0:
            parts.append(_two_digits_to_words(crore) + ' Crore')
        if lakh > 0:
            parts.append(_two_digits_to_words(lakh) + ' Lakh')
        if thousand > 0:
            parts.append(_two_digits_to_words(thousand) + ' Thousand')
        if hundred > 0:
            parts.append(_three_digits_to_words(hundred))
        
        rupees_str = ' '.join(parts).strip() + ' Rupees'
    else:
        rupees_str = ''
    
    if paise > 0:
        paise_str = _two_digits_to_words(paise) + ' Paise'
        if rupees_str:
            return f"{rupees_str} and {paise_str} Only"
        else:
            return f"{paise_str} Only"
            
    return f"{rupees_str} Only"


def format_inr(number, decimals=2, auto_decimals=False) -> str:
    """Format number into Indian currency format (e.g. 31,08,863.40 or 26,34,630)."""
    if number is None:
        return "0" if auto_decimals else ("0.00" if decimals > 0 else "0")
    try:
        val = float(number)
    except (ValueError, TypeError):
        return "0" if auto_decimals else ("0.00" if decimals > 0 else "0")
    
    sign = '-' if val < 0 else ''
    val = abs(val)
    
    if auto_decimals:
        if abs(val - round(val)) < 0.001:
            dec = 0
        else:
            dec = 2
    else:
        dec = decimals
        
    if dec > 0:
        fmt = f"{{:.{dec}f}}".format(val)
        parts = fmt.split('.')
        integer_part = parts[0]
        decimal_part = '.' + parts[1]
    else:
        integer_part = str(int(round(val)))
        decimal_part = ''
        
    if len(integer_part) <= 3:
        formatted = integer_part
    else:
        last3 = integer_part[-3:]
        rest = integer_part[:-3]
        groups = []
        while len(rest) > 2:
            groups.insert(0, rest[-2:])
            rest = rest[:-2]
        if rest:
            groups.insert(0, rest)
        formatted = ','.join(groups) + ',' + last3
        
    return f"{sign}{formatted}{decimal_part}"


def calculate_taxes(items_data: list, customer_state_code: str, company_state_code: str = '33') -> dict:
    """
    Computes line item totals, subtotal, CGST, SGST, IGST, total GST, and grand total.
    Intra-state (same state code): CGST (half) + SGST (half)
    Inter-state (different state code): IGST (full)
    """
    cust_code = str(customer_state_code or '').strip().zfill(2)
    comp_code = str(company_state_code or '33').strip().zfill(2)
    is_interstate = (cust_code != comp_code)
    
    subtotal = 0.0
    cgst_total = 0.0
    sgst_total = 0.0
    igst_total = 0.0
    processed_items = []
    
    for idx, item in enumerate(items_data, start=1):
        try:
            qty = float(item.get('quantity', 1))
        except (ValueError, TypeError):
            qty = 1.0
        try:
            unit_price = float(item.get('unit_price', 0))
        except (ValueError, TypeError):
            unit_price = 0.0
        try:
            gst_rate = float(item.get('gst_rate', 18.0))
        except (ValueError, TypeError):
            gst_rate = 18.0
            
        line_total = round(qty * unit_price, 2)
        subtotal += line_total
        
        if is_interstate:
            item_igst = round(line_total * (gst_rate / 100.0), 2)
            igst_total += item_igst
            item_cgst = 0.0
            item_sgst = 0.0
        else:
            half_rate = gst_rate / 2.0
            item_cgst = round(line_total * (half_rate / 100.0), 2)
            item_sgst = round(line_total * (half_rate / 100.0), 2)
            cgst_total += item_cgst
            sgst_total += item_sgst
            item_igst = 0.0
            
        processed_items.append({
            'serial_no': idx,
            'description': item.get('description', '').strip(),
            'quantity': qty,
            'unit_price': unit_price,
            'uom': item.get('uom', 'Nos').strip() or 'Nos',
            'gst_rate': gst_rate,
            'total_value': line_total,
            'cgst_amount': item_cgst,
            'sgst_amount': item_sgst,
            'igst_amount': item_igst
        })
        
    subtotal = round(subtotal, 2)
    cgst_total = round(cgst_total, 2)
    sgst_total = round(sgst_total, 2)
    igst_total = round(igst_total, 2)
    total_gst = round(igst_total if is_interstate else (cgst_total + sgst_total), 2)
    grand_total = round(subtotal + total_gst, 2)
    
    return {
        'is_interstate': is_interstate,
        'subtotal': subtotal,
        'cgst_amount': cgst_total,
        'sgst_amount': sgst_total,
        'igst_amount': igst_total,
        'total_gst': total_gst,
        'grand_total': grand_total,
        'amount_in_words': amount_to_words(grand_total),
        'items': processed_items
    }

