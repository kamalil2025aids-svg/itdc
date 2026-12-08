/**
 * ITDC Professional Quotation Generator - Form Script
 * Real-time tax calculations, dynamic row management, customer autofill
 */

document.addEventListener('DOMContentLoaded', function () {
    const tableBody = document.getElementById('productsTableBody');
    const addRowBtn = document.getElementById('addRowBtn');
    const customerSelect = document.getElementById('customerSelect');
    const stateSelect = document.getElementById('customerState');
    const stateCodeInput = document.getElementById('customerStateCode');
    const companyStateCode = document.getElementById('companyStateCode')?.value || '33';

    // State code mapping
    const stateCodeMap = {
        'Tamil Nadu': '33', 'Kerala': '32', 'Karnataka': '29', 'Andhra Pradesh': '37',
        'Telangana': '36', 'Maharashtra': '27', 'Delhi': '07', 'Gujarat': '24',
        'West Bengal': '19', 'Puducherry': '34', 'Uttar Pradesh': '09', 'Rajasthan': '08',
        'Madhya Pradesh': '23', 'Haryana': '06', 'Punjab': '03', 'Bihar': '10',
        'Odisha': '21', 'Assam': '18', 'Jharkhand': '20', 'Chhattisgarh': '22',
        'Uttarakhand': '05', 'Himachal Pradesh': '02', 'Jammu and Kashmir': '01',
        'Goa': '30', 'Chandigarh': '04', 'Tripura': '16', 'Manipur': '14',
        'Meghalaya': '17', 'Nagaland': '13', 'Arunachal Pradesh': '12', 'Mizoram': '15',
        'Sikkim': '11', 'Ladakh': '38', 'Dadra & Nagar Haveli and Daman & Diu': '26',
        'Andaman & Nicobar Islands': '35', 'Lakshadweep': '31'
    };

    // Indian Number to Words Generator in JS
    const ONES = ['', 'One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine',
        'Ten', 'Eleven', 'Twelve', 'Thirteen', 'Fourteen', 'Fifteen', 'Sixteen',
        'Seventeen', 'Eighteen', 'Nineteen'];
    const TENS = ['', '', 'Twenty', 'Thirty', 'Forty', 'Fifty', 'Sixty', 'Seventy', 'Eighty', 'Ninety'];

    function twoDigitsToWords(n) {
        if (n < 20) return ONES[n];
        return (TENS[Math.floor(n / 10)] + (n % 10 ? ' ' + ONES[n % 10] : '')).trim();
    }

    function threeDigitsToWords(n) {
        let hundred = Math.floor(n / 100);
        let rem = n % 100;
        let res = '';
        if (hundred > 0) res += ONES[hundred] + ' Hundred';
        if (rem > 0) {
            if (res) res += ' ';
            res += twoDigitsToWords(rem);
        }
        return res;
    }

    function amountToWords(amount) {
        let val = Math.round(Number(amount) * 100) / 100;
        if (!val || val <= 0) return 'Zero Rupees Only';

        let rupees = Math.floor(val);
        let paise = Math.round((val - rupees) * 100);

        let parts = [];
        let n = rupees;
        let crore = Math.floor(n / 10000000);
        n %= 10000000;
        let lakh = Math.floor(n / 100000);
        n %= 100000;
        let thousand = Math.floor(n / 1000);
        n %= 1000;
        let hundred = n;

        if (crore > 0) parts.push(twoDigitsToWords(crore) + ' Crore');
        if (lakh > 0) parts.push(twoDigitsToWords(lakh) + ' Lakh');
        if (thousand > 0) parts.push(twoDigitsToWords(thousand) + ' Thousand');
        if (hundred > 0) parts.push(threeDigitsToWords(hundred));

        let rupeesStr = parts.join(' ').trim() + ' Rupees';
        if (paise > 0) {
            let paiseStr = twoDigitsToWords(paise) + ' Paise';
            return rupeesStr ? `${rupeesStr} and ${paiseStr} Only` : `${paiseStr} Only`;
        }
        return `${rupeesStr} Only`;
    }

    // Format currency in Indian standard (e.g. 31,08,863.40)
    function formatINR(number) {
        let val = Number(number) || 0;
        let parts = val.toFixed(2).split('.');
        let integerPart = parts[0];
        let decimalPart = parts[1];

        let isNegative = integerPart.startsWith('-');
        if (isNegative) integerPart = integerPart.slice(1);

        let formatted = '';
        if (integerPart.length <= 3) {
            formatted = integerPart;
        } else {
            let last3 = integerPart.slice(-3);
            let rest = integerPart.slice(0, -3);
            let groups = [];
            while (rest.length > 2) {
                groups.unshift(rest.slice(-2));
                rest = rest.slice(0, -2);
            }
            if (rest.length > 0) groups.unshift(rest);
            formatted = groups.join(',') + ',' + last3;
        }

        return (isNegative ? '-' : '') + formatted + '.' + decimalPart;
    }

    // Recalculate everything
    window.recalculateTotals = function () {
        const rows = tableBody.querySelectorAll('tr.product-row');
        let subtotal = 0;
        let cgstTotal = 0;
        let sgstTotal = 0;
        let igstTotal = 0;

        const customerCode = (stateCodeInput?.value || '33').padStart(2, '0');
        const compCode = (companyStateCode || '33').padStart(2, '0');
        const isInterstate = (customerCode !== compCode);

        // Update tax type badge
        const taxBadge = document.getElementById('taxTypeBadge');
        if (taxBadge) {
            if (isInterstate) {
                taxBadge.className = 'badge bg-warning text-dark';
                taxBadge.innerText = 'Inter-State Transaction (IGST Applicable)';
            } else {
                taxBadge.className = 'badge bg-primary';
                taxBadge.innerText = 'Intra-State Transaction (CGST + SGST Applicable)';
            }
        }

        rows.forEach((row, idx) => {
            // Update serial number
            const sNoCell = row.querySelector('.serial-no');
            if (sNoCell) sNoCell.innerText = idx + 1;

            const qtyInput = row.querySelector('.item-qty');
            const priceInput = row.querySelector('.item-price');
            const gstSelect = row.querySelector('.item-gst');
            const totalCell = row.querySelector('.item-total');

            const qty = parseFloat(qtyInput?.value) || 0;
            const unitPrice = parseFloat(priceInput?.value) || 0;
            const gstRate = parseFloat(gstSelect?.value) || 18.0;

            const lineTotal = Math.round((qty * unitPrice) * 100) / 100;
            subtotal += lineTotal;

            if (totalCell) {
                totalCell.innerText = formatINR(lineTotal);
            }

            if (isInterstate) {
                igstTotal += Math.round((lineTotal * (gstRate / 100)) * 100) / 100;
            } else {
                let half = gstRate / 2;
                cgstTotal += Math.round((lineTotal * (half / 100)) * 100) / 100;
                sgstTotal += Math.round((lineTotal * (half / 100)) * 100) / 100;
            }
        });

        subtotal = Math.round(subtotal * 100) / 100;
        cgstTotal = Math.round(cgstTotal * 100) / 100;
        sgstTotal = Math.round(sgstTotal * 100) / 100;
        igstTotal = Math.round(igstTotal * 100) / 100;
        const totalGst = isInterstate ? igstTotal : Math.round((cgstTotal + sgstTotal) * 100) / 100;
        const grandTotal = Math.round((subtotal + totalGst) * 100) / 100;

        // Update DOM elements
        const subtotalEl = document.getElementById('summarySubtotal');
        if (subtotalEl) subtotalEl.innerText = '₹ ' + formatINR(subtotal);

        const cgstRow = document.getElementById('cgstRow');
        const sgstRow = document.getElementById('sgstRow');
        const igstRow = document.getElementById('igstRow');

        const cgstVal = document.getElementById('summaryCGST');
        const sgstVal = document.getElementById('summarySGST');
        const igstVal = document.getElementById('summaryIGST');

        if (isInterstate) {
            if (cgstRow) cgstRow.style.display = 'none';
            if (sgstRow) sgstRow.style.display = 'none';
            if (igstRow) igstRow.style.display = 'flex';
            if (igstVal) igstVal.innerText = '₹ ' + formatINR(igstTotal);
        } else {
            if (cgstRow) cgstRow.style.display = 'flex';
            if (sgstRow) sgstRow.style.display = 'flex';
            if (igstRow) igstRow.style.display = 'none';
            if (cgstVal) cgstVal.innerText = '₹ ' + formatINR(cgstTotal);
            if (sgstVal) sgstVal.innerText = '₹ ' + formatINR(sgstTotal);
        }

        const totalGstEl = document.getElementById('summaryTotalGST');
        if (totalGstEl) totalGstEl.innerText = '₹ ' + formatINR(totalGst);

        const grandTotalEl = document.getElementById('summaryGrandTotal');
        if (grandTotalEl) grandTotalEl.innerText = '₹ ' + formatINR(grandTotal);

        const wordsEl = document.getElementById('summaryAmountWords');
        const words = amountToWords(grandTotal);
        if (wordsEl) wordsEl.innerText = words;

        // Hidden input fields for form submission
        const hSubtotal = document.getElementById('hiddenSubtotal');
        const hCgst = document.getElementById('hiddenCgst');
        const hSgst = document.getElementById('hiddenSgst');
        const hIgst = document.getElementById('hiddenIgst');
        const hTotalGst = document.getElementById('hiddenTotalGst');
        const hGrandTotal = document.getElementById('hiddenGrandTotal');
        const hAmountWords = document.getElementById('hiddenAmountWords');
        const hIsInterstate = document.getElementById('hiddenIsInterstate');

        if (hSubtotal) hSubtotal.value = subtotal;
        if (hCgst) hCgst.value = cgstTotal;
        if (hSgst) hSgst.value = sgstTotal;
        if (hIgst) hIgst.value = igstTotal;
        if (hTotalGst) hTotalGst.value = totalGst;
        if (hGrandTotal) hGrandTotal.value = grandTotal;
        if (hAmountWords) hAmountWords.value = words;
        if (hIsInterstate) hIsInterstate.value = isInterstate ? '1' : '0';
    };

    // State change event
    if (stateSelect) {
        stateSelect.addEventListener('change', function () {
            const selectedState = this.value;
            if (stateCodeMap[selectedState]) {
                if (stateCodeInput) stateCodeInput.value = stateCodeMap[selectedState];
            }
            recalculateTotals();
        });
    }

    if (stateCodeInput) {
        stateCodeInput.addEventListener('input', recalculateTotals);
    }

    // Add Row functionality
    if (addRowBtn && tableBody) {
        addRowBtn.addEventListener('click', function () {
            const rowCount = tableBody.querySelectorAll('tr.product-row').length + 1;
            const existingCatalogSelect = tableBody.querySelector('.product-catalog-select');
            const catalogHtml = existingCatalogSelect 
                ? `<div class="mb-1"><select class="form-select form-select-sm product-catalog-select" style="font-size: 0.75rem;">${existingCatalogSelect.innerHTML}</select></div>` 
                : '';

            const tr = document.createElement('tr');
            tr.className = 'product-row';
            tr.innerHTML = `
                <td class="text-center serial-no fw-bold">${rowCount}</td>
                <td>
                    ${catalogHtml}
                    <textarea class="form-control form-control-sm item-desc" name="item_description[]" rows="2" placeholder="Product or service description with specifications..." required></textarea>
                </td>
                <td style="width: 100px;">
                    <input type="number" class="form-control form-control-sm text-center item-qty" name="item_quantity[]" value="1" min="0.01" step="any" required>
                </td>
                <td style="width: 130px;">
                    <input type="number" class="form-control form-control-sm text-end item-price" name="item_unit_price[]" value="0.00" min="0" step="0.01" required>
                </td>
                <td style="width: 90px;">
                    <select class="form-select form-select-sm item-uom" name="item_uom[]">
                        <option value="Nos" selected>Nos</option>
                        <option value="Sets">Sets</option>
                        <option value="Pcs">Pcs</option>
                        <option value="Units">Units</option>
                        <option value="Meters">Meters</option>
                        <option value="Lots">Lots</option>
                        <option value="Hrs">Hrs</option>
                    </select>
                </td>
                <td style="width: 95px;">
                    <select class="form-select form-select-sm item-gst" name="item_gst_rate[]">
                        <option value="18" selected>18%</option>
                        <option value="12">12%</option>
                        <option value="5">5%</option>
                        <option value="28">28%</option>
                        <option value="0">0%</option>
                    </select>
                </td>
                <td class="text-end fw-bold item-total" style="width: 130px;">
                    0.00
                </td>
                <td class="text-center" style="width: 50px;">
                    <button type="button" class="btn btn-sm btn-outline-danger btn-remove-row" title="Remove row">
                        <i class="bi bi-trash"></i>
                    </button>
                </td>
            `;
            tableBody.appendChild(tr);
            attachRowListeners(tr);
            recalculateTotals();
        });
    }

    // Attach listeners to a row
    function attachRowListeners(row) {
        const inputs = row.querySelectorAll('.item-qty, .item-price, .item-gst');
        inputs.forEach(input => {
            input.addEventListener('input', recalculateTotals);
            input.addEventListener('change', recalculateTotals);
        });

        // Product Catalog Select handler
        const catSelect = row.querySelector('.product-catalog-select');
        if (catSelect) {
            catSelect.addEventListener('change', function () {
                const opt = catSelect.options[catSelect.selectedIndex];
                if (opt && opt.value) {
                    const desc = opt.getAttribute('data-desc');
                    const price = opt.getAttribute('data-price');
                    const uom = opt.getAttribute('data-uom');
                    const gst = opt.getAttribute('data-gst');

                    const descEl = row.querySelector('.item-desc');
                    const priceEl = row.querySelector('.item-price');
                    const uomEl = row.querySelector('.item-uom');
                    const gstEl = row.querySelector('.item-gst');

                    if (descEl && desc) descEl.value = desc;
                    if (priceEl && price !== null && price !== '') priceEl.value = parseFloat(price).toFixed(2);
                    if (uomEl && uom) uomEl.value = uom;
                    if (gstEl && gst !== null && gst !== '') {
                        const gstInt = Math.round(parseFloat(gst));
                        gstEl.value = String(gstInt);
                    }
                    recalculateTotals();
                }
            });
        }

        const removeBtn = row.querySelector('.btn-remove-row');
        if (removeBtn) {
            removeBtn.addEventListener('click', function () {
                const totalRows = tableBody.querySelectorAll('tr.product-row').length;
                if (totalRows <= 1) {
                    alert('At least one product item is required in the quotation.');
                    return;
                }
                row.remove();
                recalculateTotals();
            });
        }
    }

    // Initialize existing rows
    if (tableBody) {
        tableBody.querySelectorAll('tr.product-row').forEach(row => {
            attachRowListeners(row);
        });
    }

    // Customer Selection Autofill
    if (customerSelect) {
        customerSelect.addEventListener('change', function () {
            const custId = this.value;
            if (!custId) return;

            fetch(`/api/customer/${custId}`)
                .then(res => res.json())
                .then(data => {
                    if (data.success) {
                        const cust = data.customer;
                        document.getElementById('customerName').value = cust.name || '';
                        document.getElementById('billingAddress').value = cust.billing_address || '';
                        document.getElementById('customerGstin').value = cust.gstin || '';
                        document.getElementById('customerPhone').value = cust.phone || '';
                        document.getElementById('customerEmail').value = cust.email || '';
                        if (cust.state) {
                            stateSelect.value = cust.state;
                        }
                        if (cust.state_code) {
                            stateCodeInput.value = cust.state_code;
                        } else if (stateCodeMap[cust.state]) {
                            stateCodeInput.value = stateCodeMap[cust.state];
                        }
                        recalculateTotals();
                    }
                })
                .catch(err => console.error('Error fetching customer details:', err));
        });
    }

    // Terms Dynamic Add/Remove
    const addTermBtn = document.getElementById('addTermBtn');
    const termsContainer = document.getElementById('termsContainer');
    if (addTermBtn && termsContainer) {
        addTermBtn.addEventListener('click', function () {
            const termDiv = document.createElement('div');
            termDiv.className = 'input-group mb-2 term-row';
            termDiv.innerHTML = `
                <span class="input-group-text bg-light"><i class="bi bi-dot"></i></span>
                <input type="text" class="form-control form-control-sm" name="term_text[]" placeholder="Enter term or condition..." required>
                <button type="button" class="btn btn-outline-danger btn-sm btn-remove-term"><i class="bi bi-x-lg"></i></button>
            `;
            termsContainer.appendChild(termDiv);
            termDiv.querySelector('.btn-remove-term').addEventListener('click', function () {
                termDiv.remove();
            });
        });

        termsContainer.querySelectorAll('.btn-remove-term').forEach(btn => {
            btn.addEventListener('click', function () {
                btn.closest('.term-row').remove();
            });
        });
    }

    // Initial calculation on load
    recalculateTotals();

    // Pre-fill Given Reference Details button handler
    const btnLoadSampleQuote = document.getElementById('btnLoadSampleQuote');
    if (btnLoadSampleQuote) {
        btnLoadSampleQuote.addEventListener('click', function () {
            // Fill customer details
            document.getElementById('customerName').value = 'Nava Sys Technologies';
            document.getElementById('billingAddress').value = '202A, Kamarajar Road, Coimbatore,\nCoimbatore, Tamil Nadu, India';
            document.getElementById('customerGstin').value = '33AAHFA7876M1ZX';
            document.getElementById('customerPhone').value = '+91 8850925764';
            document.getElementById('customerEmail').value = 'sales@navasys.com';
            if (stateSelect) stateSelect.value = 'Tamil Nadu';
            if (stateCodeInput) stateCodeInput.value = '33';

            // Reference items list
            const sampleItems = [
                {
                    desc: 'Lenovo Thinkpad E14- 21T9005VIG/ Intel Core 7 Processor@240H /16GB Ram/512GB SSD/14"WUXGA/Win11 Pro/3yrs Premier Support With Bag',
                    qty: 15,
                    price: 112000,
                    uom: 'Nos',
                    gst: 18
                },
                {
                    desc: 'Additional 16GB DDR5 5600Mhz Laptop Ram',
                    qty: 15,
                    price: 21900,
                    uom: 'Nos',
                    gst: 18
                },
                {
                    desc: 'Benq GW2790Q 27" QHD Monitor',
                    qty: 15,
                    price: 13250,
                    uom: 'Nos',
                    gst: 18
                },
                {
                    desc: 'Logitech K120 wired Keyboard',
                    qty: 15,
                    price: 550,
                    uom: 'Nos',
                    gst: 18
                },
                {
                    desc: 'Lenovo Ideapad Slim3 Intel Core i7 Processor@13th Gen13620H/16GB DDR5/512SSD/15.3"IPS Display Windows11SL/MSO/One Year Warranty /83K100CJIN',
                    qty: 2,
                    price: 76990,
                    uom: 'Nos',
                    gst: 18
                },
                {
                    desc: 'MSI Crosshair 18HX AIA2XWGXKG-096IN Laptop Intel Ultra 9 Processor@275HX/32GB Ram/1TBSSD/RTX5070 12GB raphics/IPS QHD+18 240Hz/24 Zone RGB /Window 11 home 2Years Warranty',
                    qty: 1,
                    price: 252900,
                    uom: 'Nos',
                    gst: 18
                },
                {
                    desc: 'Microsoft® Windows Professional 11 64-bit All Languages (license via email)',
                    qty: 1,
                    price: 12250,
                    uom: 'Nos',
                    gst: 18
                }
            ];

            // Clear table
            tableBody.innerHTML = '';

            sampleItems.forEach((itm, idx) => {
                const tr = document.createElement('tr');
                tr.className = 'product-row';
                tr.innerHTML = `
                    <td class="text-center serial-no fw-bold">${idx + 1}</td>
                    <td>
                        <textarea class="form-control form-control-sm item-desc" name="item_description[]" rows="2" required>${itm.desc}</textarea>
                    </td>
                    <td style="width: 100px;">
                        <input type="number" class="form-control form-control-sm text-center item-qty" name="item_quantity[]" value="${itm.qty}" min="0.01" step="any" required>
                    </td>
                    <td style="width: 130px;">
                        <input type="number" class="form-control form-control-sm text-end item-price" name="item_unit_price[]" value="${itm.price}" min="0" step="0.01" required>
                    </td>
                    <td style="width: 90px;">
                        <select class="form-select form-select-sm item-uom" name="item_uom[]">
                            <option value="Nos" ${itm.uom === 'Nos' ? 'selected' : ''}>Nos</option>
                            <option value="Sets">Sets</option>
                            <option value="Pcs">Pcs</option>
                            <option value="Units">Units</option>
                        </select>
                    </td>
                    <td style="width: 95px;">
                        <select class="form-select form-select-sm item-gst" name="item_gst_rate[]">
                            <option value="18" ${itm.gst === 18 ? 'selected' : ''}>18%</option>
                            <option value="12">12%</option>
                            <option value="5">5%</option>
                            <option value="28">28%</option>
                            <option value="0">0%</option>
                        </select>
                    </td>
                    <td class="text-end fw-bold item-total" style="width: 130px;">0.00</td>
                    <td class="text-center" style="width: 50px;">
                        <button type="button" class="btn btn-sm btn-outline-danger btn-remove-row" title="Remove row">
                            <i class="bi bi-trash"></i>
                        </button>
                    </td>
                `;
                tableBody.appendChild(tr);
                attachRowListeners(tr);
            });

            recalculateTotals();
        });
    }
});

