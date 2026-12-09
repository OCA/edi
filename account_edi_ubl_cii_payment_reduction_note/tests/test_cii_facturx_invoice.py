# Copyright 2026 NICO SOLUTIONS - ENGINEERING & IT
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html

from odoo.tests import TransactionCase, tagged

from odoo.addons.account_edi_ubl_cii.tools import cii_facturx_invoice


@tagged("post_install", "-at_install")
class TestCiiFacturxInvoice(TransactionCase):
    def test_included_note_schema_contains_content_code(self):
        included_note_schema = cii_facturx_invoice.ExchangedDocument.get(
            "ram:IncludedNote"
        )
        self.assertIsNotNone(included_note_schema)
        self.assertIn("ram:ContentCode", included_note_schema)
