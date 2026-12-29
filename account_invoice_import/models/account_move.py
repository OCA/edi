# Copyright 2015-2021 Akretion France (https://www.akretion.com/)
# @author: Alexis de Lattre <alexis.delattre@akretion.com>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import is_html_empty
from odoo.tools.misc import format_amount


class AccountMove(models.Model):
    _inherit = "account.move"

    import_warnings = fields.Html(readonly=True, copy=False)
    show_import_warnings = fields.Boolean(compute="_compute_show_import_warnings")
    import_partner_data = fields.Json()
    # the difference with the module account_invoice_check_total
    # from OCA/account-invoicing is that this one is only used for imports
    # It don't have to be set when manually encoding an invoice
    # It is not readonly because, if there was an error in parsing,
    # the user needs to be able to fix the amount. Only used of vendor bills/refunds
    import_check_total = fields.Monetary(
        string="Import Verification Total",
        copy=False,
    )
    imported = fields.Boolean(readonly=True, copy=False)

    @api.depends("state", "import_warnings")
    def _compute_show_import_warnings(self):
        for move in self:
            show = False
            if move.state == "draft" and not is_html_empty(move.import_warnings):
                show = True
            move.show_import_warnings = show

    def _post(self, soft=True):
        for move in self:
            if (
                move.imported
                and move.is_purchase_document()
                and not move.currency_id.is_zero(move.import_check_total)
                and move.currency_id.compare_amounts(
                    move.import_check_total, move.amount_total
                )
            ):
                raise UserError(
                    self.env._(
                        "The total amount of the vendor bill/refund in Odoo "
                        "(%(amount_total)s) is different from the total amount "
                        "read on the imported invoice (%(import_check_total)s).",
                        amount_total=format_amount(
                            self.env, move.amount_total, move.currency_id
                        ),
                        import_check_total=format_amount(
                            self.env, move.import_check_total, move.currency_id
                        ),
                    )
                )
        return super()._post(soft=soft)

    def _invoice_import_set_partner_and_update_lines(self, partner):
        self.ensure_one()
        if self.is_purchase_document() and self.ref:
            existing_inv = self.search(
                [
                    ("company_id", "=", self.company_id.id),
                    ("commercial_partner_id", "=", partner.commercial_partner_id.id),
                    ("ref", "=ilike", self.ref),
                    ("move_type", "=", self.move_type),
                ],
                limit=1,
            )
            if existing_inv:
                raise UserError(
                    self.env._(
                        "The invoice on which you are trying to update the partner "
                        "already exists: %s.",
                        existing_inv.display_name,
                    )
                )
        initial_fp = self.fiscal_position_id
        fp = partner.property_account_position_id
        self.write({"partner_id": partner.id})
        # Writing 'partner_id' triggers the update of payment terms, payment mode,
        # fiscal_position_id, etc... on the invoice because they are all computed
        # fields now
        if fp and not initial_fp:
            assert self.fiscal_position_id == fp
            account_map = {}  # key = source account, value = dest account
            tax_map = {}
            for acc_entry in fp.account_ids:
                if acc_entry.account_src_id and acc_entry.account_dest_id:
                    account_map[acc_entry.account_src_id.id] = (
                        acc_entry.account_dest_id.id
                    )
            for tax_entry in fp.tax_ids:
                tax_map[tax_entry.tax_src_id.id] = tax_entry.tax_dest_id.id or False
            for iline in self.invoice_line_ids.filtered(
                lambda x: x.display_type == "product"
            ):
                vals = {}
                if iline.account_id.id in account_map:
                    vals["account_id"] = account_map[iline.account_id.id]
                if iline.tax_ids:
                    new_tax_ids = []
                    for tax in iline.tax_ids:
                        new_tax_id = tax_map.get(tax.id, tax.id)
                        if new_tax_id:
                            new_tax_ids.append(new_tax_id)
                    if new_tax_ids != iline.tax_ids.ids:
                        vals["tax_ids"] = [Command.set(new_tax_ids)]
                if vals:
                    iline.write(vals)
