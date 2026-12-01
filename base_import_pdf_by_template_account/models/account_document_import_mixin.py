# Copyright 2026 Tecnativa - Víctor Martínez
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).
from odoo import Command, models


class AccountDocumentImportMixin(models.AbstractModel):
    _inherit = "account.document.import.mixin"

    def _import_base_import_pdf_by_template(self, record, file_data, new=False):
        """Method to process the PDF with base_import_pdf_by_template_account
        if any template is available (similar to account_edi_ubl_cii)."""
        template_model = self.env["base.import.pdf.template"]
        if "company_id" in record._fields and record.company_id:
            template_model = template_model.with_company(record.company_id.id)
        total_templates = template_model.search_count([("model", "=", record._name)])
        if total_templates == 0:
            return False
        wizard = self.env["wizard.base.import.pdf.upload"].create(
            {
                "model": record._name,
                "record_ref": f"{record._name},{record.id}",
                "attachment_ids": [Command.set(file_data["attachment"].ids)],
            }
        )
        wizard.with_context(skip_template_not_found_error=True).action_process()
        return True

    def _get_edi_decoder(self, file_data, new=False):
        if file_data["import_file_type"] == "pdf":
            template_model = self.env["base.import.pdf.template"]
            if "company_id" in self._fields and self.company_id:
                template_model = template_model.with_company(self.company_id.id)
            total_templates = template_model.search_count([("model", "=", self._name)])
            if total_templates > 0:
                return {
                    "priority": 20,
                    "decoder": self._import_base_import_pdf_by_template,
                }
        return super()._get_edi_decoder(file_data=file_data, new=new)
