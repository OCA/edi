# Copyright 2026 NICO SOLUTIONS - ENGINEERING & IT
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html

from odoo.addons.account_edi_ubl_cii.tools import cii_facturx_invoice

supply_chain_trade = cii_facturx_invoice.SupplyChainTrade
delivery_schema = supply_chain_trade["ram:ApplicableHeaderTradeDelivery"]

supply_chain_trade["ram:ApplicableHeaderTradeDelivery"] = {
    "ram:ShipToTradeParty": delivery_schema["ram:ShipToTradeParty"],
    "ram:ActualDeliverySupplyChainEvent": delivery_schema[
        "ram:ActualDeliverySupplyChainEvent"
    ],
    "ram:DeliveryNoteReferencedDocument": {
        "ram:IssuerAssignedID": {},
    },
}
