To include the payment reduction note in the CII / Factur-X XML export:
1. Install this module.
2. Override the _include_reduction_in_payment_note(vals) method in another addon.
3. Implement the business-specific logic to determine whether a payment reduction agreement applies.
4. If the method returns True, the export automatically adds an IncludedNote to the generated XML.

NOTE: The payment reduction note is disabled by default. It is only included when another module overrides the hook and enables it.
