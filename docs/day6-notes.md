# Day 6: Inspecting, forging, and verifying SAML assertions

## Goal
Capture a real SAML assertion and read it field by field, then prove why
signature verification matters by forging one and watching the unverified
SP accept it, then fix the SP so it doesn't.

## Part A: Capture and annotate
Installed SAML-tracer in Chrome and captured Alice's login assertion.
Full field-by-field annotation is in
[`docs/saml-assertion-annotated.md`](saml-assertion-annotated.md).

Key findings from the first capture:
- No `AttributeStatement` was present. SAML attribute statements had moved
  out of the Edit SAML wizard in this Okta console version, to the
  **Sign On tab → Attribute Statements (SAML) → Show legacy configuration**.
  Added firstName, lastName, email, department, and a `groups` attribute
  (Matches regex `.*`), which also picks up Okta's built-in `Everyone` group.
- `AuthnContextClassRef` is a configured label (`PasswordProtectedTransport`),
  not a record that MFA occurred. An app cannot verify from the assertion
  alone that MFA happened; it can only trust that Okta's policy ran before
  issuing the assertion.
- The login is IdP-initiated (no `InResponseTo`).
- The validity window is 5 minutes before and after issuance, limiting how
  long a stolen assertion is useful.

## Part B: Forge an assertion
Copied a real captured assertion, changed the NameID from
`alice@efren-tech.com` to `admin@efren-tech.com`, and added a fabricated
`Admins` value to the `groups` attribute, leaving the `<ds:Signature>`
block untouched. POSTed it directly to the SP with curl, bypassing Okta.

**Result (before signature verification):** every structural check that
was still valid (Status, Audience) passed, and the SP rendered the page
as an accepted login showing the fabricated identity and group. The SP
had no code path that verified the signature, so content could be altered
without detection.

Full write-up: [`docs/saml-forgery-finding.md`](saml-forgery-finding.md).

## Part C: Add real signature verification
Exported Okta's signing certificate from a captured assertion into
`okta.pem`, installed `signxml` and `cryptography`, and rewrote the SP to:
1. Verify the Assertion's XML signature against that certificate.
2. **Enforce** every check — reject with 403 if any single check fails,
   rather than just displaying a PASS/FAIL report.

**Result after the fix:**
- The same forged file: signature check FAILS ("Signature verification
  failed"), request rejected, no session created.
- A fresh genuine login from Okta: all 6 checks PASS, accepted normally.

## Problems and debugging

| Issue | Cause | Fix |
|---|---|---|
| SAML attribute sections missing from the Edit wizard | Okta relocated them to the Sign On tab in this console version (OIE release 2025.12.0) | Used "Show legacy configuration" on Sign On tab |
| `okta.pem` failed `openssl x509` / `signxml` with cryptic decode errors | Malformed/rebuilt PEM file; also `signxml`'s `x509_cert=` expected a parsed object, not raw PEM bytes, in the installed version | Loaded the certificate explicitly with `cryptography.x509.load_pem_x509_certificate()` and passed the parsed object to `signxml` |
| Forged test showed Destination/Recipient as FAIL even though the URLs matched | `SAML_ACS_URL` was unset in the terminal actually running `sp.py` (env vars don't persist across terminals/restarts) | Re-exported the variable in the correct terminal before restarting the server |
| Signature check initially computed correctly but the forged login was still accepted | The code calculated PASS/FAIL per check but never acted on the result | Added explicit enforcement: any FAIL → 403, no session |

## What I learned
- A SAML assertion is delivered by the browser via an auto-submitted POST,
  not sent directly between servers.
- Checking Destination, Audience, and timing confirms an assertion is
  well-formed and fresh — it does not confirm who issued it. Only
  signature verification does that.
- Computing a check and enforcing it are two different things. A security
  check with no consequence attached provides no protection.
- Okta console UI locations change between versions; documentation written
  for one version can point to the wrong place in another.
