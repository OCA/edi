# Copyright 2026 NICO SOLUTIONS - ENGINEERING & IT
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html

from odoo.addons.account_edi_ubl_cii.tools import cii_facturx_invoice

included_note_schema = cii_facturx_invoice.ExchangedDocument.setdefault(
    "ram:IncludedNote", {}
)
included_note_schema.setdefault("ram:ContentCode", {})
