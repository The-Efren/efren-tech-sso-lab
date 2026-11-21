# SAML flow: Efren Tech CRM

## What SAML solves
Before SSO, a user needs a separate password for every app. SAML lets Okta
authenticate the user once and vouch for them to each app with a signed
message, so the app never sees the user's password.

## The actors
- **Identity Provider (IdP):** Okta. Authenticates the user and issues a
  signed assertion.
- **Service Provider (SP):** the app (here, a fictional CRM). Trusts Okta's
  signature and grants access based on the assertion.
- **The browser:** carries the assertion from Okta to the app. The two
  servers never talk to each other directly in this flow.

## Step by step (IdP-initiated, as built)

1. **User clicks the app tile on Okta's dashboard.**
   Okta has already authenticated the user for this session (username,
   password, and MFA, enforced by the authentication policy attached to
   this app).

2. **Okta builds a SAML assertion.**
   A signed XML document stating who the user is (NameID), which app it is
   for (Audience), how long it is valid (Conditions), and any extra facts
   (Attributes: name, department, group membership).

3. **Okta returns an HTML page with the assertion embedded in a hidden form.**
   A script on that page submits the form automatically.

4. **The browser POSTs the form to the app's ACS URL.**
   This is the Assertion Consumer Service endpoint, the one specific address
   the app told Okta to deliver assertions to.

5. **The app validates the assertion before trusting it.**
   - Status is Success
   - Destination and Recipient match this app's own ACS URL
   - Audience matches this app's entity ID
   - The current time is inside the validity window (NotBefore / NotOnOrAfter)
   - **The XML signature is cryptographically valid against Okta's certificate**

   Any single failure must reject the login outright. A check that is
   computed but not enforced provides no protection (see Day 6 finding).

6. **If every check passes, the app grants access** using the identity and
   attributes in the assertion, with no password exchanged.

## IdP-initiated vs. SP-initiated
This lab implements IdP-initiated login: the user starts at Okta, not at the
app, so there is no prior request to match against (no `InResponseTo`).
SP-initiated login instead starts at the app, which redirects the user to
Okta with an `AuthnRequest`; the resulting assertion's `InResponseTo` ties it
back to that request. SP-initiated is the more common pattern for a user
visiting an app's URL directly, and it closes off certain replay scenarios
IdP-initiated cannot. This SP does not implement the SP-initiated path.

## Security findings from this build
1. **Checks that are computed but not enforced are not security.** An
   earlier version of the SP displayed a PASS/FAIL report but accepted the
   login regardless of the result.
2. **Signature verification is the one check that confirms identity.**
   Destination, Audience, and timing confirm an assertion is well-formed and
   fresh; only the signature confirms Okta actually issued it. A forged
   assertion with a fabricated user and group was accepted until signature
   verification was added and enforced (see
   [`docs/saml-forgery-finding.md`](saml-forgery-finding.md)).
3. **The assertion does not prove MFA occurred.** `AuthnContextClassRef` is a
   configured label, not evidence. The app must trust that Okta's policy ran
   correctly before issuing the assertion.
4. **Full field-by-field reference:**
   [`docs/saml-assertion-annotated.md`](saml-assertion-annotated.md).

## Result
The Efren Tech CRM is the first app in this lab behind SSO and enforced MFA,
with a verified trust relationship between Okta and the app.
