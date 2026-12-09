# Copyright 2025-2026 bosd
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
"""Per-field extraction rule for a DB-stored invoice2data template.

Selection lists are driven from the lib's canonical schema
(``invoice2data.extract.schema``) so adding a new canonical field there
automatically becomes selectable here -- no parallel maintenance.
"""

import logging

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

logger = logging.getLogger(__name__)


# Canonical fields of ``invoice2data.extract.schema``, used with the releases
# of the lib that do not ship it yet (< 1.0).
FALLBACK_FIELDS = frozenset(
    {
        "issuer",
        "vat",
        "partner_name",
        "partner_street",
        "partner_street2",
        "partner_street3",
        "partner_city",
        "partner_zip",
        "country_code",
        "state_code",
        "partner_email",
        "partner_website",
        "telephone",
        "mobile",
        "partner_ref",
        "siren",
        "partner_coc",
        "company_vat",
        "amount",
        "amount_untaxed",
        "amount_tax",
        "date",
        "date_due",
        "date_start",
        "date_end",
        "invoice_number",
        "currency",
        "currency_symbol",
        "bic",
        "iban",
        "note",
        "narration",
        "payment_reference",
        "payment_unece_code",
        "incoterm",
        "mandate_id",
        "lines",
    }
)


def _field_selection(self):
    """Best-effort selection list from the lib's canonical schema.

    Odoo invokes selection callables with ``self`` bound, so the parameter
    is required even though we do not use it.
    """
    try:
        from invoice2data.extract import schema

        names = schema.INVOICE_FIELDS
    except ImportError:
        names = FALLBACK_FIELDS
    return [(name, name.replace("_", " ").title()) for name in sorted(names)]


class Invoice2dataTemplateField(models.Model):
    _name = "invoice2data.template.field"
    _description = "Per-field extraction rule for a DB-stored invoice2data template"
    _order = "sequence, id"

    template_id = fields.Many2one(
        comodel_name="invoice2data.template",
        ondelete="cascade",
        required=True,
        index=True,
    )
    sequence = fields.Integer(default=10)
    name = fields.Selection(
        selection=_field_selection,
        required=True,
        help="Canonical invoice2data field name (from `extract/schema.py`).",
    )
    parser = fields.Selection(
        selection=[
            ("regex", "Regex"),
            ("static", "Static value"),
            ("lines", "Lines block (advanced)"),
        ],
        default="regex",
        required=True,
    )
    regex = fields.Char(
        help="Capture-group regex; used when parser is 'regex' or 'lines'.",
    )
    static_value = fields.Char(
        help="Constant value emitted as-is; used when parser is 'static'.",
    )
    type = fields.Selection(
        selection=[
            ("char", "Text"),
            ("int", "Integer"),
            ("float", "Float"),
            ("date", "Date"),
        ],
        default="char",
    )
    # Per-field `replace` (issue invoice2data#497)
    replace_pattern = fields.Char(string="Replace pattern")
    replace_repl = fields.Char(string="Replace with")
    # Issue invoice2data#652
    extract_number = fields.Boolean(
        help=(
            "Pluck the first numeric token from the captured value before "
            "type coercion. Useful for `12123 Stk.` -> `12123`. Only honoured "
            "when type is Integer or Float."
        ),
    )

    @api.constrains("parser", "regex", "static_value")
    def _check_parser_args(self):
        for line in self:
            if line.parser in {"regex", "lines"} and not line.regex:
                raise ValidationError(
                    _(
                        "Field '%(field)s' uses parser '%(parser)s' but has "
                        "no regex set.",
                        field=line.name,
                        parser=line.parser,
                    )
                )
            if line.parser == "static" and not line.static_value:
                raise ValidationError(
                    _(
                        "Field '%(field)s' uses parser 'static' but has no value set.",
                        field=line.name,
                    )
                )

    def _to_field_dict(self):
        """Render this row as the dict the invoice2data template expects."""
        self.ensure_one()
        if self.parser == "static":
            return {"parser": "static", "value": self.static_value or ""}
        spec = {"parser": self.parser, "regex": self.regex or ""}
        if self.type and self.type != "char":
            spec["type"] = self.type
        if self.replace_pattern:
            spec["replace"] = [self.replace_pattern, self.replace_repl or ""]
        if self.extract_number and self.type in {"int", "float"}:
            spec["extract_number"] = True
        return spec
