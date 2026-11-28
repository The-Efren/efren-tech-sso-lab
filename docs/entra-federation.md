# Stretch goal: Federate Okta with Microsoft Entra ID

## Goal
Configure Entra ID as an upstream Identity Provider for Okta (Entra ID
authenticates the user; Okta trusts the resulting SAML assertion and
completes the sign-in), using an existing Entra ID tenant on the Free
tier — no Conditional Access or governance features required.

## Architecture
```
User → Okta (routing rule matches user) → redirect to Entra ID
     → Entra ID authenticates (password + any MFA Entra enforces)
     → Entra ID posts a signed SAML assertion back to Okta
     → Okta matches the assertion to an existing user → session granted
```
This is the same SAML trust relationship built on Days 5-6, with the roles
reversed: Entra ID is now the IdP, and Okta itself is the Service Provider.

## Setup summary
1. Created a SAML 2.0 Identity Provider entry in Okta (Security → Identity
   Providers), which generated Okta's own Audience URI and Assertion
   Consumer Service URL.
2. Created a non-gallery Enterprise Application for Okta inside Entra ID,
   using Okta's generated values as the Identifier and Reply URL.
3. Downloaded Entra ID's SAML signing certificate and uploaded it to
   Okta's Identity Provider configuration, completing the trust.
4. Added an Okta Identity Provider routing rule to direct a specific test
   user to Entra ID instead of Okta's own password check.
5. Assigned a test user to the Enterprise Application in Entra ID.

## Problems found and fixed

| # | Issue | Diagnosis | Fix |
|---|---|---|---|
| 1 | Routing rule redirected every user instantly, before any email was typed | Rule's "User matches" condition was set to **Anything**, not scoped to the test user | Changed to **User attribute** matching the test user's email specifically |
| 2 | Login failed with a generic Okta error after a valid-looking Microsoft sign-in | Certificate thumbprint mismatch between what Okta had on file and Entra ID's actual signing cert | Verified both thumbprints independently with PowerShell (`X509Certificate2`), confirmed the mismatch, re-uploaded the correct certificate |
| 3 | System Log showed `Unable to transform email to username` / `Transformed userName was empty` | Two competing account-matching settings were both active: "Use Persistent Name ID" (expects an opaque identifier) and IdP Username mapped to `idpuser.email` (expects a plain email) — the two are mutually exclusive, and the empty transform came from this conflict | Reworked the matching strategy to use `idpuser.subjectNameId` and unchecked Persistent Name ID matching |
| 4 | Entra ID claims (email, first/last name) weren't arriving as Okta expected | Entra's SAML claim URIs didn't line up with the attribute names Okta's IdP config expected | Corrected the attribute mapping on the Entra ID side to the correct claim URIs |
| 5 | An optional `mobilePhone` attribute Okta expected was never sent by Entra | Not every custom attribute has a default Entra ID claim | Temporarily unmapped it rather than blocking the flow on an optional field |
| 6 | JIT provisioning attempted to create a duplicate account for a user who already existed in both directories | Account linking wasn't enabled, so Okta defaulted to Just-In-Time creation instead of linking to the existing user | Addressed via automatic account linking so the existing Okta user is matched instead of duplicated |
| 7 | Integrator Free Plan's 10-user cap was hit mid-troubleshooting | Failed JIT attempts had created stray partial user records, consuming active-user slots | Identified and removed the stray accounts to free capacity |

## Result
Inbound SAML federation from Microsoft Entra ID to Okta is working: a user
assigned in Entra ID is redirected from Okta's sign-in page to Microsoft,
authenticates there, and returns to Okta signed in as their existing,
correctly-matched Okta account — with no duplicate account created.

## What this adds to the project
Everything here reuses concepts proven in Days 5-6 (SAML assertions,
signature/certificate trust, Audience/ACS matching), but against two real,
independent vendor products instead of a hand-built lab SP. The account
*linking vs. duplicating* problem (#6) is also a direct, practical
extension of the project's core theme: getting identity matching wrong
creates exactly the kind of duplicate or orphaned account that leads to
the lingering-access problem this whole project set out to solve.
