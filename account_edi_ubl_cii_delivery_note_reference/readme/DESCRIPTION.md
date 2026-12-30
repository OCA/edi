This module extends the Odoo CII / Factur-X implementation to include delivery note references in the invoice XML.

It retrieves completed stock pickings linked to the invoice and adds their delivery note numbers to the `ApplicableHeaderTradeDelivery` section of the CII XML.

**Technical Implementation**
- Extends the `account.edi.xml.cii` model.
- Overrides the `_cii_get_applicable_header_trade_delivery_node(vals)` method.
- Retrieves the stock pickings linked to the invoice through `invoice.picking_ids`.
- Includes only completed pickings (`state == 'done'`).
- Adds each picking name as an `IssuerAssignedID` within a `DeliveryNoteReferencedDocument` element.
- Extends the Factur-X CII schema to support the `DeliveryNoteReferencedDocument` element and its `IssuerAssignedID` child.
