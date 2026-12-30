# Copyright 2026 NICO SOLUTIONS - ENGINEERING & IT
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html

from lxml import etree

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account_edi_ubl_cii.tests.common import TestUblCiiCommon


@tagged("post_install", "-at_install")
class TestDeliveryNoteReference(TestUblCiiCommon):
    namespaces = {
        "ram": (
            "urn:un:unece:uncefact:data:standard:"
            "ReusableAggregateBusinessInformationEntity:100"
        ),
    }

    def test_delivery_note_reference(self):
        invoice = self._create_invoice_one_line(
            product_id=self.product_a,
            partner_id=self.partner_a,
            post=True,
        )
        warehouse = self.env["stock.warehouse"].search(
            [("company_id", "=", invoice.company_id.id)],
            limit=1,
        )
        self.assertTrue(warehouse)
        picking_type = warehouse.out_type_id
        picking_names = ["LIEF-TEST-001", "LIEF-TEST-002"]
        pickings = (
            self.env["stock.picking"]
            .sudo()
            .create(
                [
                    {
                        "name": name,
                        "picking_type_id": picking_type.id,
                        "location_id": picking_type.default_location_src_id.id,
                        "location_dest_id": picking_type.default_location_dest_id.id,
                        "partner_id": self.partner_a.id,
                    }
                    for name in picking_names
                ]
            )
        )
        pickings.sudo().write({"state": "done"})
        invoice.sudo().write(
            {
                "picking_ids": [Command.set(pickings.ids)],
            }
        )
        self.assertTrue(all(picking.state == "done" for picking in pickings))
        xml_content = self.env["account.edi.xml.cii"]._export_invoice(invoice)[0]
        xml_tree = etree.fromstring(xml_content)
        delivery = xml_tree.find(
            ".//ram:ApplicableHeaderTradeDelivery",
            self.namespaces,
        )
        self.assertIsNotNone(delivery)
        delivery_notes = delivery.findall(
            "ram:DeliveryNoteReferencedDocument",
            self.namespaces,
        )
        self.assertEqual(len(delivery_notes), len(picking_names))
        actual_names = [
            node.findtext(
                "ram:IssuerAssignedID",
                namespaces=self.namespaces,
            )
            for node in delivery_notes
        ]
        self.assertEqual(actual_names, picking_names)
        element_names = [etree.QName(child).localname for child in delivery]
        expected_order = [
            "ShipToTradeParty",
            "ActualDeliverySupplyChainEvent",
            "DeliveryNoteReferencedDocument",
            "DeliveryNoteReferencedDocument",
        ]
        self.assertEqual(element_names, expected_order)
