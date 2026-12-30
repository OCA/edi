# Copyright 2026 NICO SOLUTIONS - ENGINEERING & IT
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html

from odoo import models


class AccountEdiXmlCii(models.AbstractModel):
    _inherit = "account.edi.xml.cii"

    def _cii_get_applicable_header_trade_delivery_node(self, vals):
        result = super()._cii_get_applicable_header_trade_delivery_node(vals)
        invoice = vals["invoice"]
        pickings = invoice.picking_ids.filtered(lambda picking: picking.state == "done")
        if pickings:
            result["ram:DeliveryNoteReferencedDocument"] = [
                {
                    "ram:IssuerAssignedID": {
                        "_text": picking.name,
                    },
                }
                for picking in pickings
            ]

        return result
