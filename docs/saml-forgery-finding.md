## Result — before the fix
All structural checks passed (Status, Destination, Recipient, Audience, and
the validity window, when tested within the time limit). The SP rendered
the page as a successful login showing NameID: admin@efren-tech.com and
groups including a fabricated "Admins" entry, despite Okta never having
issued this assertion.

## Result — after adding signature verification
The same forged file was replayed against the updated SP. The signature
check failed ("Signature verification failed"), because the forged content
no longer matched what Okta's private key had signed. The SP returned
403 Forbidden and created no session. A genuine login from Okta, captured
immediately afterward, passed all six checks including the signature and
was accepted normally.

## A secondary lesson: enforcement vs. reporting
Early in this fix, a correct signature-verification check was added, but
the code still rendered the page as accepted even when checks failed —
it computed PASS/FAIL but never acted on it. A security check that is
calculated but not enforced provides no protection. The fix required an
explicit "reject if ANY check fails" rule, not just adding the missing
check.
