This module extends Odoo's CII / Factur-X export functionality to include payment reduction agreements in the generated XML invoices.

The module adds a separate `ram:IncludedNote` element containing information about discount or bonus agreements.

The note is added through an extension hook that can be overridden by other modules to detect payment reduction agreements based on business-specific rules, such as pricelists, loyalty programs or other discount agreements.

**Important Note**

The payment reduction note is disabled by default. Existing CII / Factur-X exports remain unchanged unless another installed module explicitly enables the note by overriding the corresponding hook.

**Technical Implementation**

- Extends the `account.edi.xml.cii` model.
- Adds a separate `ram:IncludedNote` entry to the CII XML export.
- Extends the CII XML schema to support the additional `ram:ContentCode` element.
- Preserves existing Odoo-generated notes.
- Provides overridable methods for detecting payment reduction agreements and defining the note content.