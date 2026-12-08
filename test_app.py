import os
import unittest
from app import app, db
from models import CompanySettings, Customer, Quotation, QuotationItem, BankDetail, TermsCondition
import fitz

class ITDCQuotationTestCase(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    @classmethod
    def tearDownClass(cls):
        with app.app_context():
            # Remove all test records so user's live database is never polluted
            test_quotes = Quotation.query.filter(Quotation.quotation_no.like('QT-2026-9%')).all()
            for q in test_quotes:
                QuotationItem.query.filter_by(quotation_id=q.id).delete()
                db.session.delete(q)
            Customer.query.filter(Customer.name.in_(['Tech Solutions Pvt Ltd', 'Tech Solutions Pvt Ltd (Updated)', 'Bengaluru Cloud Services'])).delete()
            db.session.commit()

    def test_01_company_settings(self):
        """Test that permanent ITDC details are present and fixed."""
        with app.app_context():
            company = CompanySettings.query.first()
            self.assertIsNotNone(company)
            self.assertEqual(company.company_name, 'ITDC')
            self.assertEqual(company.full_name, 'Information Technology Distribution Company')
            self.assertEqual(company.state_code, '33')
            self.assertEqual(company.gstin, '33ECEPR2227C1Z0')
            self.assertIn('9384248383', company.phone1)
            self.assertIn('9585123475', company.phone2)
            self.assertEqual(company.email, 'itdccoimbatore@gmail.com')
            print("✓ Test 1 Passed: Permanent ITDC company details verified.")

    def test_02_dashboard_and_pages_render(self):
        """Test dashboard, quotations list, customers, and settings pages."""
        r = self.client.get('/')
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'ITDC', r.data)

        r = self.client.get('/quotations')
        self.assertEqual(r.status_code, 200)

        r = self.client.get('/customers')
        self.assertEqual(r.status_code, 200)

        r = self.client.get('/settings')
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'33ECEPR2227C1Z0', r.data)
        print("✓ Test 2 Passed: Dashboard and all main pages render cleanly.")

    def test_03_create_quotation_intra_state(self):
        """Test creating an intra-state quotation (Tamil Nadu - State 33: CGST + SGST)."""
        with app.app_context():
            existing = Quotation.query.filter_by(quotation_no='QT-2026-9001').first()
            if existing:
                db.session.delete(existing)
                db.session.commit()

        post_data = {
            'customer_name': 'Tech Solutions Pvt Ltd',
            'billing_address': '45 Cross Cut Road, Gandhipuram, Coimbatore - 641012',
            'customer_state': 'Tamil Nadu',
            'customer_state_code': '33',
            'customer_gstin': '33ABCDE1234F1Z5',
            'customer_phone': '9876543210',
            'customer_email': 'procurement@techsolutions.in',
            'quotation_no': 'QT-2026-9001',
            'quotation_date': '19 Nov 2026',
            'validity_days': '2',
            'validity_date': '21 Nov 2026',
            'payment_terms': '100% Advance',
            'delivery_period': '1 Week',
            'warranty': 'OEM Warranty',
            'status': 'Draft',
            'item_description[]': ['Dell Latitude 5440 i7/16GB/512GB SSD', 'Dell 24 inch IPS Monitor'],
            'item_quantity[]': ['2', '2'],
            'item_unit_price[]': ['75000', '12500'],
            'item_uom[]': ['Nos', 'Nos'],
            'item_gst_rate[]': ['18', '18'],
            'term_text[]': ['Prices inclusive of taxes.', 'Payment 100% Advance.'],
            'action': 'save'
        }

        r = self.client.post('/quotation/new', data=post_data, follow_redirects=True)
        self.assertEqual(r.status_code, 200)

        with app.app_context():
            q = Quotation.query.filter_by(quotation_no='QT-2026-9001').first()
            self.assertIsNotNone(q)
            self.assertFalse(q.is_interstate)
            # Subtotal: (2 * 75000) + (2 * 12500) = 150000 + 25000 = 175000
            self.assertEqual(q.subtotal, 175000.0)
            # CGST 9%: 15750.0, SGST 9%: 15750.0, IGST: 0
            self.assertEqual(q.cgst_amount, 15750.0)
            self.assertEqual(q.sgst_amount, 15750.0)
            self.assertEqual(q.igst_amount, 0.0)
            self.assertEqual(q.total_gst, 31500.0)
            self.assertEqual(q.grand_total, 206500.0)
            self.assertEqual(len(q.items), 2)
            print("✓ Test 3 Passed: Intra-state quotation created and CGST+SGST verified.")

    def test_04_create_quotation_inter_state(self):
        """Test creating an inter-state quotation (Karnataka - State 29: IGST)."""
        with app.app_context():
            existing = Quotation.query.filter_by(quotation_no='QT-2026-9002').first()
            if existing:
                db.session.delete(existing)
                db.session.commit()

        post_data = {
            'customer_name': 'Bengaluru Cloud Services',
            'billing_address': '12 Electronic City, Phase 1, Bangalore - 560100',
            'customer_state': 'Karnataka',
            'customer_state_code': '29',
            'customer_gstin': '29XYZAB5678C1Z2',
            'customer_phone': '9845012345',
            'customer_email': 'cloud@bengaluru.in',
            'quotation_no': 'QT-2026-9002',
            'quotation_date': '19 Nov 2026',
            'validity_days': '3',
            'validity_date': '22 Nov 2026',
            'payment_terms': '50% Advance, 50% on Delivery',
            'delivery_period': '2 Weeks',
            'warranty': '3 Years On-site',
            'status': 'Sent',
            'item_description[]': ['HP ProLiant Server DL380 Gen10', 'Cisco 24-Port Gigabit Switch'],
            'item_quantity[]': ['1', '2'],
            'item_unit_price[]': ['250000', '35000'],
            'item_uom[]': ['Nos', 'Nos'],
            'item_gst_rate[]': ['18', '18'],
            'term_text[]': ['Prices subject to revision after validity.', 'On-site installation included.'],
            'action': 'save'
        }

        r = self.client.post('/quotation/new', data=post_data, follow_redirects=True)
        self.assertEqual(r.status_code, 200)

        with app.app_context():
            q = Quotation.query.filter_by(quotation_no='QT-2026-9002').first()
            self.assertIsNotNone(q)
            self.assertTrue(q.is_interstate)
            # Subtotal: 250000 + 70000 = 320000
            self.assertEqual(q.subtotal, 320000.0)
            # Inter-state: CGST = 0, SGST = 0, IGST 18% = 57600
            self.assertEqual(q.cgst_amount, 0.0)
            self.assertEqual(q.sgst_amount, 0.0)
            self.assertEqual(q.igst_amount, 57600.0)
            self.assertEqual(q.total_gst, 57600.0)
            self.assertEqual(q.grand_total, 377600.0)
            print("✓ Test 4 Passed: Inter-state quotation created and IGST verified.")

    def test_05_edit_quotation(self):
        """Test editing an existing quotation."""
        with app.app_context():
            existing = Quotation.query.filter_by(quotation_no='QT-2026-9005').first()
            if existing:
                db.session.delete(existing)
                db.session.commit()

            q = Quotation(
                quotation_no='QT-2026-9005',
                quotation_date='19 Nov 2026',
                customer_name='Original Name',
                billing_address='Original Address',
                customer_state='Tamil Nadu',
                customer_state_code='33',
                subtotal=1000.0,
                grand_total=1180.0
            )
            db.session.add(q)
            db.session.flush()
            db.session.add(QuotationItem(
                quotation_id=q.id,
                serial_no=1,
                description='Original item',
                quantity=1,
                unit_price=1000,
                uom='Nos',
                gst_rate=18.0,
                total_value=1000.0
            ))
            db.session.commit()
            qid = q.id

        post_data = {
            'customer_name': 'Tech Solutions Pvt Ltd (Updated)',
            'billing_address': '45 Cross Cut Road, Gandhipuram, Coimbatore - 641012',
            'customer_state': 'Tamil Nadu',
            'customer_state_code': '33',
            'customer_gstin': '33ABCDE1234F1Z5',
            'customer_phone': '9876543210',
            'customer_email': 'procurement@techsolutions.in',
            'quotation_no': 'QT-2026-9005',
            'quotation_date': '19 Nov 2026',
            'validity_days': '5',
            'validity_date': '24 Nov 2026',
            'payment_terms': '100% Advance',
            'delivery_period': 'Immediate',
            'warranty': 'OEM Warranty',
            'status': 'Accepted',
            'item_description[]': ['Dell Latitude 5440 i7', 'Dell 24 inch Monitor', 'Wireless Mouse'],
            'item_quantity[]': ['2', '2', '2'],
            'item_unit_price[]': ['75000', '12500', '1500'],
            'item_uom[]': ['Nos', 'Nos', 'Nos'],
            'item_gst_rate[]': ['18', '18', '18'],
            'term_text[]': ['Prices inclusive of taxes.'],
            'action': 'save'
        }

        r_edit_get = self.client.get(f'/quotation/{qid}/edit')
        self.assertEqual(r_edit_get.status_code, 200)

        r = self.client.post(f'/quotation/{qid}/edit', data=post_data, follow_redirects=True)
        self.assertEqual(r.status_code, 200)

        with app.app_context():
            updated = db.session.get(Quotation, qid)
            self.assertEqual(updated.customer_name, 'Tech Solutions Pvt Ltd (Updated)')
            self.assertEqual(updated.status, 'Accepted')
            self.assertEqual(len(updated.items), 3)
            # New Subtotal: (2*75000) + (2*12500) + (2*1500) = 150000 + 25000 + 3000 = 178000
            self.assertEqual(updated.subtotal, 178000.0)
            self.assertEqual(updated.grand_total, 210040.0)
            print("✓ Test 5 Passed: Quotation editing and recalculation verified.")

    def test_06_pdf_generation_and_important_notes_absence(self):
        """Test PDF download, automatic space-filling layout, and absence of IMPORTANT NOTES."""
        with app.app_context():
            q = Quotation.query.first()
            qid = q.id

        r = self.client.get(f'/quotation/{qid}/pdf')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.content_type, 'application/pdf')

        test_pdf_path = 'test_downloaded.pdf'
        with open(test_pdf_path, 'wb') as f:
            f.write(r.data)

        # Inspect PDF with PyMuPDF
        doc = fitz.open(test_pdf_path)
        self.assertGreaterEqual(len(doc), 1, "PDF must have at least 1 page.")
        self.assertLessEqual(len(doc), 2, "Standard quotation PDF should fit within 2 pages.")

        all_pages_text = "\n".join(page.get_text() for page in doc)
        p1_text = doc[0].get_text()

        # Check Page 1 content
        self.assertIn("ITDC", p1_text)
        self.assertIn("QUOTATION", p1_text)
        self.assertIn("FROM", p1_text)
        self.assertIn("BILLED TO", p1_text)

        # Check quotation summary & bank sections across the generated PDF
        self.assertIn("TERMS & CONDITIONS", all_pages_text)
        self.assertIn("GRAND TOTAL", all_pages_text)
        self.assertIn("BANK DETAILS", all_pages_text)

        # CRITICAL TEST: Check that "IMPORTANT NOTES" is completely absent from all pages!
        for page_idx, page in enumerate(doc, start=1):
            self.assertNotIn("IMPORTANT NOTES", page.get_text(), f"CRITICAL ERROR: 'IMPORTANT NOTES' was found on Page {page_idx}!")

        # Test a compact 1-item quotation fills onto 1 page automatically without blank space
        post_data = {
            'customer_name': 'Tech Solutions Pvt Ltd',
            'billing_address': '45 Cross Cut Road, Gandhipuram, Coimbatore - 641012',
            'customer_state': 'Tamil Nadu',
            'customer_state_code': '33',
            'customer_gstin': '33ABCDE1234F1Z5',
            'customer_phone': '9876543210',
            'customer_email': 'procurement@techsolutions.in',
            'quotation_no': 'QT-2026-9006',
            'quotation_date': '19 Nov 2026',
            'validity_days': '2',
            'validity_date': '21 Nov 2026',
            'payment_terms': '100% Advance',
            'delivery_period': '1 Week',
            'warranty': 'OEM Warranty',
            'status': 'Draft',
            'item_description[]': ['HP Laptop 126'],
            'item_quantity[]': ['1'],
            'item_unit_price[]': ['40000'],
            'item_uom[]': ['Nos'],
            'item_gst_rate[]': ['18'],
            'term_text[]': ['Prices inclusive of taxes.', 'Payment 100% Advance.'],
            'action': 'save'
        }
        self.client.post('/quotation/new', data=post_data, follow_redirects=True)
        with app.app_context():
            compact_q = Quotation.query.filter_by(quotation_no='QT-2026-9006').first()
            compact_qid = compact_q.id

        r_compact = self.client.get(f'/quotation/{compact_qid}/pdf')
        self.assertEqual(r_compact.status_code, 200)
        compact_pdf_path = 'test_compact.pdf'
        with open(compact_pdf_path, 'wb') as f:
            f.write(r_compact.data)
        compact_doc = fitz.open(compact_pdf_path)
        self.assertEqual(len(compact_doc), 1, "1-item quotation must automatically fit on 1 page without empty space.")
        compact_text = compact_doc[0].get_text()
        self.assertIn("TERMS & CONDITIONS", compact_text)
        self.assertIn("GRAND TOTAL", compact_text)
        self.assertIn("BANK DETAILS", compact_text)
        self.assertIn("REGISTERED OFFICE", compact_text)
        self.assertNotIn("DISTRIBUTION HUB", compact_text)
        compact_doc.close()
        if os.path.exists(compact_pdf_path):
            os.remove(compact_pdf_path)

        print("✓ Test 6 Passed: PDF generated cleanly with automatic space-filling and no IMPORTANT NOTES!")

if __name__ == '__main__':
    unittest.main()
