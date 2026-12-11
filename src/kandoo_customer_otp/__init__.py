"""Customer-link pairing and OTP path — executable reference of PRODUCT-LOGIC §5.

PO-approved semantics [M] pinned here (Kandoo PRODUCT-LOGIC, C# repo docs):

- §5: a number can request a code **only if at least one invoice exists for it**;
  otherwise **no SMS and a generic reply**.
- §5: each invoice-notification SMS for that number grants **two** verification
  codes; beyond that the customer contacts support and the PO resets the
  counter in the admin page.
- §5: **3 wrong entries lock**; one device may try at most **3 different
  numbers per day**; **per-IP limits**; **a verified device is remembered**;
  **all values configurable**.
- §2/§5: the SMS carries **one fixed link** (no per-invoice links); pairing is
  the fixed link plus the OTP-verified number: after login the customer sees
  all invoices of that number **grouped by store** with badges (paid / balance
  due / new) and a "new invoice from <store>" banner.
- §3 (customer-number switch, decided 2026-12-01): a sale issued with the
  switch OFF gets **no digital invoice and no SMS**, and the customer never
  sees it in the customer app.

Honest scope: the *semantics* above are PO-approved; the HTTP wire shapes in
``vectors/customer-otp-parity-v1.json`` mirror the PROPOSED customer API
(``docs/vectors/customer-api-v1-2-proposed.json`` in the C# repo — "PROPOSED,
not an accepted contract") and are themselves marked PROPOSED.  Exact SMS and
button wording is undecided ([?], PRODUCT-LOGIC §11) and is out of scope.
"""

from .engine import (
    GENERIC_REPLY,
    CustomerOtpEngine,
    OtpPolicy,
    Outcome,
)

__all__ = [
    "GENERIC_REPLY",
    "CustomerOtpEngine",
    "OtpPolicy",
    "Outcome",
]
