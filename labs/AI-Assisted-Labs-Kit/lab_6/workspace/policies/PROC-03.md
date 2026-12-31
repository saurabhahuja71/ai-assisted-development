# PROC-03 Invoice Matching and Holds

## 1. Three-way match
Every supplier invoice is matched against its purchase order and the goods receipt. An invoice is matched when quantities and prices agree within tolerance. A matched invoice that was put on hold by mistake may be released.

## 2. Price tolerance
The price tolerance is 2 percent of the PO amount or 500 USD, whichever is lower. An invoice above the PO amount by more than the tolerance is placed on hold with a price variance reason.

## 3. Receipt holds
An invoice for goods with no recorded receipt is placed on hold until the receiver records the receipt. Services are received by the requester confirming completion in Acme ERP.

## 4. Releasing a hold
A price variance hold is released only when the buyer amends the PO or the supplier issues a credit note. Accounts Payable may not release a price variance hold without one of these documents.

## 5. Escalation
Invoices on hold for more than 10 days are escalated to the AP supervisor, and the supplier is notified through the Supplier Portal.

## 6. Duplicate invoices
An invoice with the same purchase order, supplier and amount as an earlier invoice is a duplicate. Duplicates are rejected after a person in Accounts Payable confirms them.
