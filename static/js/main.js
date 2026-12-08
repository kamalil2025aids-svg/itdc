/**
 * ITDC Professional Quotation Generator - Main JavaScript
 */

function updateQuotationStatus(quotationId, newStatus) {
    if (!confirm(`Are you sure you want to mark this quotation as "${newStatus}"?`)) {
        return;
    }
    
    fetch(`/quotation/${quotationId}/status`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ status: newStatus })
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            window.location.reload();
        } else {
            alert(data.error || 'Failed to update status');
        }
    })
    .catch(err => alert('Network error: ' + err));
}

function deleteQuotation(quotationId, quotationNo) {
    if (!confirm(`Are you sure you want to delete quotation "${quotationNo}"? This action cannot be undone.`)) {
        return;
    }
    
    fetch(`/quotation/${quotationId}/delete`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        }
    })
    .then(res => res.json())
    .then(data => {
        if (data.success) {
            window.location.href = '/quotations';
        } else {
            alert(data.error || 'Failed to delete quotation');
        }
    })
    .catch(err => alert('Network error: ' + err));
}

// Quick client-side table filter
function filterTable(inputId, tableId) {
    const input = document.getElementById(inputId);
    const filter = input.value.toLowerCase();
    const table = document.getElementById(tableId);
    if (!table) return;
    const trs = table.getElementsByTagName('tr');

    for (let i = 1; i < trs.length; i++) {
        const text = trs[i].textContent || trs[i].innerText;
        if (text.toLowerCase().indexOf(filter) > -1) {
            trs[i].style.display = '';
        } else {
            trs[i].style.display = 'none';
        }
    }
}

