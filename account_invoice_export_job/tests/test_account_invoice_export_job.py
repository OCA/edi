# Copyright 2023 Camptocamp SA
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html)

from unittest.mock import MagicMock, patch

from odoo.tests import tagged

from odoo.addons.account_invoice_export.tests.common import CommonCase
from odoo.addons.queue_job.tests.common import mock_with_delay, trap_jobs


@tagged("post_install", "-at_install")
class TestExportAcountInvoiceJob(CommonCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()

    @patch("odoo.addons.account_invoice_export.models.account_move.requests")
    def test_invoice_export_job_is_delayed(self, mock_requests):
        """Check export invoice is run as a job."""
        method_name = "_job_export_invoice"
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_requests.post.return_value = mock_response
        invoice = self.invoice_1.with_context(resend_ebill=True)
        with mock_with_delay() as (delayable_cls, delayable):
            invoice.export_invoice()
            self.assertEqual(delayable_cls.call_count, 1)
            delay_args, delay_kwargs = delayable_cls.call_args
            self.assertEqual(delay_args, (self.invoice_1,))
            method = getattr(delayable, method_name)
            self.assertEqual(method.call_count, 1)
            self.assertEqual(delay_kwargs["description"], "Export eBill to HttpPost")

    @patch("odoo.addons.account_invoice_export.models.account_move.requests.post")
    def test_queued_export_completes(self, mock_post):
        """Export only when the queued job runs, not on the button call."""
        mock_post.return_value.status_code = 200
        mock_post.return_value.text = "Invoice Sent Successfully"
        with trap_jobs() as trap:
            self.invoice_1.export_invoice()
            trap.assert_jobs_count(1, only=self.invoice_1._job_export_invoice)
            self.assertFalse(self.invoice_1.invoice_exported)
            mock_post.assert_not_called()
            trap.perform_enqueued_jobs()
        mock_post.assert_called_once()
        self.assertTrue(self.invoice_1.invoice_exported)
        self.assertTrue(self.invoice_1.invoice_export_confirmed)
