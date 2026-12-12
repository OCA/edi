# Copyright 2017 Akretion
# @author: Alexis de Lattre <alexis.delattre@akretion.com>
# Copyright 2022 Camptocamp SA
# @author: Simone Orsi <simahawk@gmail.com>
# Copyright 2026 Michael Tietz (MT Software) <mtietz@mt-software.de>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

import unittest.mock
from random import randint

from odoo import Command, fields
from odoo.tests.common import TransactionCase
from odoo.tools import file_open, float_is_zero, mute_logger


class TestInvoiceImport(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref("base.main_company")
        cls.company.invoice_import_email = "alexis.delattre@testme.com"
        cls.expense_account = cls.env["account.account"].create(
            {
                "code": "612AII",
                "name": "expense account invoice import",
                "account_type": "expense",
                "company_ids": [Command.set([cls.company.id])],
            }
        )
        cls.income_account = cls.env["account.account"].create(
            {
                "code": "707AII",
                "name": "revenue account invoice import",
                "account_type": "income",
                "company_ids": [Command.set([cls.company.id])],
            }
        )
        cls.adj_debit_account = cls.env["account.account"].create(
            {
                "code": "658AII",
                "name": "Adjustment debit account",
                "account_type": "expense",
                "company_ids": [Command.set([cls.company.id])],
            }
        )
        cls.adj_credit_account = cls.env["account.account"].create(
            {
                "code": "758AII",
                "name": "Adjustment credit account",
                "account_type": "income",
                "company_ids": [Command.set([cls.company.id])],
            }
        )
        cls.company.adjustment_debit_account_id = cls.adj_debit_account.id
        cls.company.adjustment_credit_account_id = cls.adj_credit_account.id
        purchase_tax_vals = {
            "name": "Test 1% VAT",
            "description": "ZZ-VAT-buy-1.0",
            "type_tax_use": "purchase",
            "amount": 1,
            "amount_type": "percent",
            "unece_type_id": cls.env.ref("account_tax_unece.tax_type_vat").id,
            "unece_categ_id": cls.env.ref("account_tax_unece.tax_categ_s").id,
            "company_id": cls.company.id,
        }
        cls.purchase_tax = cls.env["account.tax"].create(purchase_tax_vals)
        cls.purchase_tax_2 = cls.env["account.tax"].create(
            dict(
                purchase_tax_vals,
                name="Test 2% VAT",
                description="ZZ-VAT-buy-2.0",
                amount=2,
            )
        )
        sale_tax_vals = purchase_tax_vals.copy()
        sale_tax_vals.update({"description": "ZZ-VAT-sale-1.0", "type_tax_use": "sale"})
        cls.sale_tax = cls.env["account.tax"].create(sale_tax_vals)
        cls.product = (
            cls.env["product.product"]
            .with_company(cls.company.id)
            .create(
                {
                    "name": "Expense product",
                    "default_code": "AII-TEST-PRODUCT",
                    "taxes_id": [Command.set([cls.sale_tax.id])],
                    "supplier_taxes_id": [Command.set([cls.purchase_tax.id])],
                    "property_account_income_id": cls.income_account.id,
                    "property_account_expense_id": cls.expense_account.id,
                }
            )
        )
        cls.all_import_config = [
            {
                "shrink_lines": "single",
                "account": cls.expense_account,
                "taxes": cls.purchase_tax,
                "company": cls.company,
            },
            {"shrink_lines": False, "product": cls.product, "company": cls.company},
            {
                "account": cls.expense_account,
                "company": cls.company,
            },
            {"product": cls.product, "company": cls.company},
            {"company": cls.company},
        ]

        # Define journals & partners
        cls.pur_journal1 = cls.env["account.journal"].create(
            {
                "type": "purchase",
                "code": "XXXP1",
                "name": "Test Purchase Journal 1",
                "sequence": 10,
                "company_id": cls.company.id,
            }
        )
        cls.pur_journal2 = cls.env["account.journal"].create(
            {
                "type": "purchase",
                "code": "XXXP2",
                "name": "Test Purchase Journal 2",
                "sequence": 100,
                "company_id": cls.company.id,
            }
        )
        cls.partner_with_email = cls.env["res.partner"].create(
            {
                "is_company": True,
                "name": "AgroMilk",
                "email": "invoicing@agromilk.com",
                "country_id": cls.env.ref("base.fr").id,
            }
        )
        cls.partner_with_email_with_inv_config = cls.env["res.partner"].create(
            {
                "is_company": True,
                "name": "Anevia",
                "email": "invoicing@anevia.com",
                "country_id": cls.env.ref("base.fr").id,
                "invoice_import_product_id": cls.product.id,
                "invoice_import_label": "Flamingo 220S",
            }
        )

    def _create_invoice_muted(self, parsed_inv, import_config):
        """
        A helper method to create invoice while preventing the normal
        'WARNING' logs to make the tests fail in automated pipeline
        """
        logger = "odoo.addons.account_invoice_import.wizard.account_invoice_import"
        with mute_logger(logger):
            return self.env["account.invoice.import"].create_invoice(
                parsed_inv, import_config
            )

    def test_import_in_invoice(self):
        parsed_inv = {
            "BT-1": "FAC2017/002",
            "BT-3": "380",
            "BT-5": self.company.currency_id.name,
            "BT-109": 100.0,
            "BT-112": 101.0,
            "BT-2": "2017-08-16",
            "BT-9": "2017-08-31",
            "BT-73": "2017-08-01",
            "BT-74": "2017-08-31",
            "BG-4": {"name": "Wood Corner"},
            "BG-25": [
                {
                    "BT-126": "1",
                    "BT-156": "AII-TEST-PRODUCT",
                    "BT-153": "Super test product",
                    "BT-129": 2,
                    "BT-146": 50,
                    "BT-131": 100,
                    "BT-152": 1.0,
                    "BT-151": "S",
                }
            ],
        }
        for import_c in self.all_import_config:
            # hack to have a unique vendor inv ref
            parsed_inv["BT-1"] = f"INV-{randint(100000, 999999)}"
            import_c["purchase_journal"] = self.pur_journal2
            inv = self._create_invoice_muted(parsed_inv, import_c)
            self.assertEqual(inv.move_type, "in_invoice")
            self.assertEqual(inv.ref, parsed_inv["BT-1"])
            self.assertEqual(inv.company_id.id, self.company.id)
            self.assertFalse(
                inv.currency_id.compare_amounts(
                    inv.amount_untaxed, parsed_inv["BT-109"]
                )
            )
            self.assertFalse(
                inv.currency_id.compare_amounts(inv.amount_total, parsed_inv["BT-112"])
            )
            self.assertEqual(
                fields.Date.to_string(inv.invoice_date), parsed_inv["BT-2"]
            )
            self.assertEqual(
                fields.Date.to_string(inv.invoice_date_due), parsed_inv["BT-9"]
            )
            self.assertEqual(inv.journal_id.id, import_c["purchase_journal"].id)

    def test_import_in_invoice_with_global_adjustments(self):
        parsed_inv = {
            "BT-3": "380",
            "BT-1": "TESTAIIGLOBAL",
            "BT-5": self.company.currency_id.name,
            # lines: 50 (1% VAT) + 50 (2% VAT) = 100.00 => 0.05 to adjust
            "BT-109": 100.05,
            # VAT: 50.02 * 1% + 50.03 * 2% = 0.50 + 1.00
            "BT-112": 101.55,
            "BT-2": "2023-04-08",
            "BT-9": "2023-05-07",
            "BG-4": {"name": "Wood Corner"},
            "BG-25": [
                {
                    "BT-126": "1",
                    "BT-156": "AII-TEST-PRODUCT",
                    "BT-153": "Super test product",
                    "BT-129": 1,
                    "BT-146": 50,
                    "BT-131": 100,
                    "BT-152": 1.0,
                    "BT-151": "S",
                },
                {
                    "BT-126": "2",
                    "BT-156": "AII-TEST-PRODUCT",
                    "BT-153": "Super test product",
                    "BT-129": 1,
                    "BT-146": 50,
                    "BT-152": 2.0,  # other vat rate => 2nd adjustment line
                    "BT-151": "S",
                },
            ],
        }
        import_config = {"company": self.company}
        inv = self._create_invoice_muted(parsed_inv, import_config)
        self.assertEqual(inv.move_type, "in_invoice")
        self.assertFalse(
            inv.currency_id.compare_amounts(inv.amount_untaxed, parsed_inv["BT-109"])
        )
        self.assertFalse(
            inv.currency_id.compare_amounts(inv.amount_total, parsed_inv["BT-112"])
        )
        # 2 product lines + 2 adjustment lines (1 per tax, prorata of VAT amount)
        self.assertEqual(len(inv.invoice_line_ids), 4)
        adj_lines = inv.invoice_line_ids.filtered(lambda x: not x.product_id)
        self.assertEqual(adj_lines.tax_ids, self.purchase_tax | self.purchase_tax_2)
        self.assertAlmostEqual(sum(adj_lines.mapped("price_subtotal")), 0.05)

    def test_import_out_invoice(self):
        parsed_inv = {
            "BT-2": "2017-08-16",
            "BT-5": self.company.currency_id.name,
            "BG-7": {"name": "Deco Addict"},
            "BT-109": 270,
            "BT-112": 272.70,
            "BG-25": [
                {
                    "BT-126": "1",
                    "BT-156": "AII-TEST-PRODUCT",
                    "BT-153": "Super product",
                    "BT-129": 3,
                    "BT-148": 100,
                    "BT-147-00": [{"BT-147": 10}],
                    "BT-146": 90,
                    "BT-134": "2017-08-01",
                    "BT-135": "2017-08-31",
                    "BT-152": 1.0,
                    "BT-151": "S",
                }
            ],
        }
        for import_config in self.all_import_config:
            import_config["invoice_type"] = "out"
            if import_config.get("shrink_lines"):
                continue
            inv = self._create_invoice_muted(parsed_inv, import_config)
            self.assertFalse(
                inv.currency_id.compare_amounts(inv.amount_untaxed, 270.00)
            )
            self.assertFalse(inv.currency_id.compare_amounts(inv.amount_total, 272.70))
            self.assertEqual(
                fields.Date.to_string(inv.invoice_date), parsed_inv["BT-2"]
            )

    _fake_email = """
Received: by someone@example.com
Message-Id: <v0214040cad6a13935723@foo.com>
Mime-Version: 1.0
Content-Type: text/plain; charset="us-ascii"
Date: Thursday, 4 Jun 1998 09:43:14 -0800
To: project-discussion@example.com
From: Nina Marton <nina@example.com>
Subject: Happy Birthday

Happy Birthday!
See you this evening,
Nina
"""

    def test_email_gateway_multi_comp_1_matching(self):
        comp = self.env["res.company"].create(
            {
                "name": "Let it fail INC",
                "invoice_import_email": "project-discussion@example.com",
            }
        )
        logger_name = "odoo.addons.account_invoice_import.wizard.account_invoice_import"

        mock_parse = unittest.mock.patch.object(
            type(self.env["mail.thread"]), "message_parse"
        )
        with self.assertLogs(logger_name) as watcher:
            # NOTE: for some reason in tests the msg is not parsed properly
            # and message_dict is kind of empty.
            # Nevertheless, it doesn't really matter
            # because here we want to make sure that the code works as expected
            # when a msg is properly parsed.
            with mock_parse as mocked:
                mocked_msg = {
                    "to": "project-discussion@example.com",
                    "email_from": "Nina Marton <nina@example.com>",
                    "message_id": "<v0214040cad6a13935723@foo.com>",
                    "references": "",
                    "in_reply_to": "",
                    "subject": "Happy Birthday",
                    "recipients": "project-discussion@example.com",
                    "body": self._fake_email,
                    "date": "2022-05-26 10:30:00",
                }
                mocked.return_value = mocked_msg
                self.env["mail.thread"].with_context(
                    mail_channel_noautofollow=True
                ).message_process("account.invoice.import", self._fake_email)
            expected_msgs = (
                f"New email received. "
                f"Date: {mocked_msg['date']}, Message ID: {mocked_msg['message_id']}. "
                f"Executing with user ID {self.env.user.id}",
                f"Matched message {mocked_msg['message_id']}: "
                f"importing invoices in company ID {comp.id}",
                "The email has no attachments, skipped.",
            )
            for msg in expected_msgs:
                self.assertIn(msg, "\n".join(watcher.output))

    def test_email_gateway_multi_comp_none_matching(self):
        self.env["res.company"].create({"name": "Let it fail INC"})
        logger_name = "odoo.addons.account_invoice_import.wizard.account_invoice_import"
        with self.assertLogs(logger_name, "ERROR") as watcher:
            self.env["mail.thread"].with_context(
                mail_channel_noautofollow=True
            ).message_process("account.invoice.import", self._fake_email)
            expected_msg = (
                "Mail gateway in multi-company setup: mail ignored. "
                "No destination found for message_id ="
            )
            self.assertIn(expected_msg, watcher.output[0])

    def prepare_email_with_attachment(self, sender_email):
        file_name = "unknown_invoice.pdf"
        file_path = f"account_invoice_import/tests/test_files/{file_name}"
        with file_open(file_path, "rb") as f:
            pdf_file = f.read()
        msg_dict = {
            "email_from": f'"My supplier" <{sender_email}>',
            "to": self.company.invoice_import_email,
            "subject": "Invoice n°1242",
            "body": "Please find enclosed your PDF invoice",
            "message_id": "<v0214040cad98743824@foo.com>",
            "attachments": [
                self.env["mail.thread"]._Attachment(file_name, pdf_file, {})
            ],
        }
        return msg_dict

    def test_email_no_partner_match(self):
        sender_email = "invoicing@unknownsupplier.com"
        msg_dict = self.prepare_email_with_attachment(sender_email)
        self.env["account.invoice.import"].message_new(msg_dict)
        move = self.env["account.move"].search(
            [
                ("company_id", "=", self.company.id),
                ("move_type", "=", "in_invoice"),
                ("invoice_source_email", "like", sender_email),
                ("state", "=", "draft"),
            ]
        )
        self.assertEqual(len(move), 1)
        self.assertFalse(move.partner_id)
        self.assertTrue(self.company.currency_id.is_zero(move.amount_total))
        self.assertFalse(move.invoice_date)

    def test_email_partner_no_invoice_config(self):
        sender_email = self.partner_with_email.email
        msg_dict = self.prepare_email_with_attachment(sender_email)
        self.env["account.invoice.import"].message_new(msg_dict)
        move = self.env["account.move"].search(
            [
                ("company_id", "=", self.company.id),
                ("move_type", "=", "in_invoice"),
                ("partner_id", "=", self.partner_with_email.id),
                ("state", "=", "draft"),
            ]
        )
        self.assertEqual(len(move), 1)
        self.assertTrue(self.company.currency_id.is_zero(move.amount_total))
        self.assertFalse(move.invoice_date)

    def test_email_partner_invoice_config(self):
        partner = self.partner_with_email_with_inv_config
        sender_email = partner.email
        msg_dict = self.prepare_email_with_attachment(sender_email)
        self.env["account.invoice.import"].message_new(msg_dict)
        move = self.env["account.move"].search(
            [
                ("company_id", "=", self.company.id),
                ("move_type", "=", "in_invoice"),
                ("partner_id", "=", partner.id),
                ("state", "=", "draft"),
            ]
        )
        self.assertEqual(len(move), 1)
        self.assertTrue(self.company.currency_id.is_zero(move.amount_total))
        self.assertFalse(move.invoice_date)
        self.assertEqual(len(move.invoice_line_ids), 1)
        iline = move.invoice_line_ids
        self.assertEqual(iline.product_id.id, self.product.id)
        self.assertEqual(iline.quantity, 1)
        self.assertEqual(iline.name, partner.invoice_import_label)
        price_prec = self.env["decimal.precision"].precision_get("Product Price")
        self.assertTrue(float_is_zero(iline.price_unit, precision_digits=price_prec))
        self.assertTrue(self.company.currency_id.is_zero(iline.price_subtotal))

    def test_import_in_invoice_fiscal_position_shrink_line(self):
        """
        The auto-applied fiscal position of the partner maps account and taxes.
        (!) This is only with "shrink lines" on the partner: else, in_invoice should
            already have correct taxes.
        """
        partner = self.env["res.partner"].create(
            {
                "is_company": True,
                "name": "AII Fiscal Position Supplier",
                "country_id": self.env.ref("base.be").id,
                "vat": "FR23334175221",
                "invoice_import_shrink_lines": "single",
            }
        )
        dest_account = self.env["account.account"].create(
            {
                "code": "613AII",
                "name": "Fiscal position expense account invoice import",
                "account_type": "expense",
                "company_ids": [Command.set([self.company.id])],
            }
        )
        dest_tax = self.purchase_tax.copy(
            {"name": "Test 0% VAT", "description": "ZZ-VAT-buy-0.0", "amount": 0}
        )
        self.env["account.fiscal.position"].create(
            {
                "name": "AII Belgium",
                "company_id": self.company.id,
                "auto_apply": True,
                "country_id": self.env.ref("base.be").id,
                "sequence": 1,
                "account_ids": [
                    Command.create(
                        {
                            "account_src_id": self.expense_account.id,
                            "account_dest_id": dest_account.id,
                        }
                    )
                ],
                "tax_ids": [
                    Command.create(
                        {
                            "tax_src_id": self.purchase_tax.id,
                            "tax_dest_id": dest_tax.id,
                        }
                    )
                ],
            }
        )
        parsed_inv = {
            "BT-2": "2017-08-16",
            "BT-5": self.company.currency_id.name,
            "BT-109": 100.0,
            "BT-112": 100.0,
            "BG-4": {"vat_identifier": partner.vat},
            "BG-25": [
                {
                    "BT-126": 1,
                    "BT-129": 2,
                    "BT-146": 50,
                    "BT-131": 100,
                    "BT-153": "Super test product",
                    "BT-156": "AII-TEST-PRODUCT",
                }
            ],
        }
        import_config = {
            "account": self.expense_account,
            "taxes": self.purchase_tax,
            "company": self.company,
        }
        inv = self._create_invoice_muted(parsed_inv, import_config)
        self.assertEqual(inv.partner_id, partner)
        self.assertEqual(len(inv.invoice_line_ids), 1)
        self.assertEqual(inv.invoice_line_ids.account_id, dest_account)
        self.assertEqual(inv.invoice_line_ids.tax_ids, dest_tax)
