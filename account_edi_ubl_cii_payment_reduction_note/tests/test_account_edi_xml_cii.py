# Copyright 2026 NICO SOLUTIONS - ENGINEERING & IT
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html

from unittest.mock import patch

from lxml import etree

from odoo.tests import tagged

from odoo.addons.account_edi_ubl_cii.tests.common import TestUblCiiCommon


@tagged("post_install", "-at_install")
class TestReductionPaymentNote(TestUblCiiCommon):
    namespaces = {
        "ram": (
            "urn:un:unece:uncefact:data:standard:"
            "ReusableAggregateBusinessInformationEntity:100"
        ),
    }

    def _create_test_invoice(self):
        self.partner_a.invoice_edi_format = "facturx"

        return self._create_invoice_one_line(
            product_id=self.product_a,
            partner_id=self.partner_a,
            post=True,
        )

    def test_reduction_payment_note_not_included(self):
        invoice = self._create_test_invoice()
        xml_tree = etree.fromstring(
            self.env["account.edi.xml.cii"]._export_invoice(invoice)[0]
        )
        note = xml_tree.find(
            './/ram:IncludedNote[ram:ContentCode="ST3"]',
            self.namespaces,
        )
        self.assertIsNone(note)

    def test_reduction_payment_note_included(self):
        invoice = self._create_test_invoice()
        cii_model = self.env["account.edi.xml.cii"]

        with patch.object(
            type(cii_model),
            "_include_reduction_in_payment_note",
            return_value=True,
        ):
            xml_tree = etree.fromstring(cii_model._export_invoice(invoice)[0])

        note = xml_tree.find(
            './/ram:IncludedNote[ram:ContentCode="ST3"]',
            self.namespaces,
        )
        self.assertIsNotNone(note)
        self.assertEqual(
            note.findtext("ram:Content", namespaces=self.namespaces),
            "Discount or bonus agreements are in place.",
        )
        self.assertEqual(
            note.findtext("ram:SubjectCode", namespaces=self.namespaces),
            "AAK",
        )
