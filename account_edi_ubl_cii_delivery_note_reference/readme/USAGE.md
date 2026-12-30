**Usage**
1. Install this module and its dependencies.
2. Ensure that the invoice is linked to the corresponding stock pickings.
3. Generate the CII / Factur-X invoice export.

The delivery note numbers are automatically retrieved from the completed stock pickings and included in the `ApplicableHeaderTradeDelivery` section of the generated XML.

No additional configuration is required. The module automatically includes the delivery note references when generating the CII / Factur-X XML.
