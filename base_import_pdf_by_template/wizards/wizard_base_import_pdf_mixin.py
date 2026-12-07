# Copyright 2024 Tecnativa - Víctor Martínez
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
import logging
from tempfile import NamedTemporaryFile

from odoo import fields, models
from odoo.exceptions import UserError
from odoo.tools.pdf import PdfReader, errors

logger = logging.getLogger(__name__)


class WizardBaseImportPdfMixin(models.AbstractModel):
    _name = "wizard.base.import.pdf.mixin"
    _description = "Wizard Base Import Pdf Mixin"

    extraction_mode = fields.Char()
    attachment_id = fields.Many2one(comodel_name="ir.attachment")

    def _pdf_text_extraction_pypdf(self, fileobj):
        res = False
        try:
            res = []
            reader = PdfReader(fileobj.name, strict=False)
            for pdf_page in reader.pages:
                res.append(pdf_page.extract_text())
            logger.info("Text extraction made with odoo.tools.pdf")
        except errors.PyPdfError as e:
            logger.warning("Text extraction with odoo.tools.pdf failed. Error: %s", e)
        return res

    def simple_pdf_text_extraction(self, file_data):
        with NamedTemporaryFile(
            "wb", prefix="odoo-simple-pdf-", suffix=".pdf"
        ) as fileobj:
            fileobj.write(file_data)
            fileobj.flush()
            method = f"_pdf_text_extraction_{self.extraction_mode}"
            res = False
            if hasattr(self, method):
                res = getattr(self, method)(fileobj)
        if not res:
            raise UserError(self.env._("Odoo could not extract the text from the PDF."))
        return res

    def _fallback_parse_pdf(self, file_data):
        return self.simple_pdf_text_extraction(file_data)

    def _parse_pdf(self, data=False):
        file_data = (data or self.attachment_id.raw).content
        parsed_item = self._fallback_parse_pdf(file_data)
        return parsed_item or {}

    def _parse_pdf_grouped(self):
        """In some cases we need to get the text in all possible extraction modes
        (e.g. when we do not know which template to apply)."""
        res = {}
        extraction_modes = dict(
            self._fields["extraction_mode"]._description_selection(self.env)
        )
        file_data = self.attachment_id.raw.content
        for extraction_mode in list(extraction_modes.keys()):
            self.extraction_mode = extraction_mode
            res[extraction_mode] = self._fallback_parse_pdf(file_data)
        return res
