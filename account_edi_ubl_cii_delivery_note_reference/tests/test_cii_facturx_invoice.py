# Copyright 2026 NICO SOLUTIONS - ENGINEERING & IT
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html

from odoo.tests import TransactionCase, tagged

from odoo.addons.account_edi_ubl_cii.tools import cii_facturx_invoice


@tagged("post_install", "-at_install")
class TestCiiFacturxInvoice(TransactionCase):
    def test_delivery_note_reference_schema(self):
        delivery_schema = cii_facturx_invoice.SupplyChainTrade.get(
            "ram:ApplicableHeaderTradeDelivery"
        )
        self.assertIsNotNone(delivery_schema)
        self.assertIn(
            "ram:DeliveryNoteReferencedDocument",
            delivery_schema,
        )
        self.assertIn(
            "ram:IssuerAssignedID",
            delivery_schema["ram:DeliveryNoteReferencedDocument"],
        )
