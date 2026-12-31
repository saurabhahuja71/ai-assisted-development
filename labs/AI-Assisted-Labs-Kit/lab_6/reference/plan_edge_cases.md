**Price tolerance (PROC-03 §2)**

| Case | Input | Expected | Why |
|---|---|---|---|
| rate applies | PO 4,300.00 | 86.00 | below 25,000 the 2 percent is lower |
| both are equal | PO 25,000.00 | 500.00 | the turning point |
| cap applies | PO 25,001.00 and 64,000.00 | 500.00 | above the turning point |
| exactly at the limit | PO 4,300.00, invoice 4,386.00 | accepted | "by more than the tolerance" is held |
| one cent above | invoice 4,386.01 | held | first refused value |
| invoice below PO | PO 18,400.00, invoice 1,200.00 | accepted | a partial invoice is not a variance |
| PO of zero or less | 0, -1 | error | a tolerance makes no sense |

**Routing (PROC-02, PROC-03)**

| Case | Expected | Why |
|---|---|---|
| each rule alone | its own route | basic behaviour |
| blocked and any other problem | compliance_review | no payment to a blocked supplier |
| duplicate and variance | reject_duplicate | a duplicate is never negotiated |
| supplier on hold, otherwise fine | release | PROC-02 §2: may be paid |
| 9, 10 and 11 days on hold | escalate only at 11 | "more than 10 days" |
| unknown invoice | error, no route | never guess |

**Unclear in the policy:** the order when a blocked supplier sends a duplicate; whether days are calendar or working days; whether the amounts include tax.
