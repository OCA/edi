# Copyright 2026 NICO SOLUTIONS - ENGINEERING & IT
# License AGPL-3 - See http://www.gnu.org/licenses/agpl-3.0.html

from odoo import models


class AccountEdiXmlCii(models.AbstractModel):
    _inherit = "account.edi.xml.cii"

    def _cii_get_included_note_node(self, vals):
        nodes = super()._cii_get_included_note_node(vals)

        if self._include_reduction_in_payment_note(vals):
            content_code, content, subject_code = (
                self._cii_add_reduction_in_payment_note(vals)
            )

            nodes.append(
                {
                    "ram:ContentCode": {"_text": content_code},
                    "ram:Content": {"_text": content},
                    "ram:SubjectCode": {"_text": subject_code},
                }
            )

        return nodes

    def _include_reduction_in_payment_note(self, vals):
        # Override this method in another addon.
        return False

    def _cii_add_reduction_in_payment_note(self, vals):
        return (
            "ST3",
            self.env._("Discount or bonus agreements are in place."),
            "AAK",
        )
