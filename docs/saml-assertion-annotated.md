# Annotated SAML assertion (Alice → Efren Tech CRM)

Captured with SAML-tracer in Chrome during an IdP-initiated login.
Signature values, the certificate body, the issuer ID, and the codespace
address are shortened or redacted. All users are fictional.

## The shape of the message

```
Response (envelope, signed)
├── Issuer
├── Signature (over the Response)
├── Status
└── Assertion (the signed note about the user, also signed)
    ├── Issuer
    ├── Signature (over the Assertion)
    ├── Subject         who the note is about
    ├── Conditions      when it is valid and for which app
    └── AuthnStatement  how and when the user authenticated
```

## Response (the envelope)

| Field | Value | What it means |
|---|---|---|
| Destination | `https://[codespace]-8001.app.github.dev/saml/acs` | Where the browser must deliver this. The SP checks it equals its own ACS URL. |
| ID | `id-8577549603...` | Unique ID of the Response. The signature's Reference points to it. |
| IssueInstant | `2026-11-20T02:09:38.843Z` | When Okta created it. |
| Version | `2.0` | SAML 2.0. |
| InResponseTo | *absent* | No earlier SP request exists, so this is an **IdP-initiated** login. |
| Issuer | `http://www.okta.com/exk[REDACTED]` | Who is vouching. Appears on the Response and the Assertion. |
| Status | `...status:Success` | Okta says the authentication succeeded. |

## Signatures (the seal)

| Field | Value | What it means |
|---|---|---|
| Signed elements | Response **and** Assertion | Two separate signatures, each covering its own element. |
| CanonicalizationMethod | `xml-exc-c14n` | Normalizes the XML before hashing, so harmless formatting changes don't break the signature. |
| Transform | `enveloped-signature` | The signature excludes itself when hashing. |
| DigestMethod | SHA-256 | Algorithm that hashes the element. |
| DigestValue (Response) | `ferDXOzoHkqFR2Eu...` | Hash of the Response content. |
| DigestValue (Assertion) | `sjDJ70sPv4uU+Fyl...` | Hash of the Assertion content. |
| SignatureMethod | RSA-SHA256 | Okta signs the hash with its **private** key. |
| SignatureValue | `RyU2ZljeFDKb...` / `uS2SbHH+LCn/...` | The seal itself, one per signature. |
| X509Certificate | `MIIDtDCCApyg...` | Okta's **public** certificate, used to check the seal. Identical in both signatures. |

**Important:** a certificate embedded in the message is supplied by whoever
sent the message, so the SP must not trust it just because it's there. The SP
should verify against the certificate it already got from Okta's app metadata.

## Subject (who)

| Field | Value | What it means |
|---|---|---|
| NameID | `alice@efren-tech.com` | The identity the SP receives. |
| NameID Format | `emailAddress` | Matches the Name ID format set in Okta. |
| SubjectConfirmation Method | `bearer` | Whoever presents this assertion is treated as the user, so it must be short-lived and checked. |
| Recipient | `https://[codespace]-8001.app.github.dev/saml/acs` | Must equal the SP's ACS URL. |
| NotOnOrAfter | `2026-11-20T02:14:38.843Z` | The subject confirmation expires 5 minutes after issue. |

## Conditions (when and for whom)

| Field | Value | What it means |
|---|---|---|
| NotBefore | `2026-11-20T02:04:38.843Z` | Not valid before this time (5 minutes before issue, allowing for clock differences). |
| NotOnOrAfter | `2026-11-20T02:14:38.843Z` | Not valid from this time onward. |
| Audience | `https://efren-tech.com/crm` | The one app this note is for. Stops replay at a different app. |

## AuthnStatement (how and when)

| Field | Value | What it means |
|---|---|---|
| AuthnInstant | `2026-11-20T02:09:08.487Z` | When Alice authenticated at Okta, about 30 seconds before the assertion was issued. |
| SessionIndex | `id1795140578...` | Identifies the Okta session (used for single logout, which is disabled here). |
| AuthnContextClassRef | `PasswordProtectedTransport` | A label for the authentication method. It does **not** record that MFA took place (see below). |

## Timeline (all times UTC)

| Time | Event |
|---|---|
| 02:04:38 | Assertion becomes valid (NotBefore) |
| 02:09:08 | Alice authenticates at Okta (AuthnInstant) |
| 02:09:38 | Okta issues the assertion (IssueInstant) |
| 02:14:38 | Assertion expires (NotOnOrAfter) |

The assertion is usable for 5 minutes after it's issued. That limits how long
a stolen assertion is useful.

## What is not in this assertion

- **No AttributeStatement.** The planned attributes (firstName, lastName,
  email, department, groups) were not sent, so an app can't see the user's
  groups. [Update this after the attributes are fixed.]
- **No proof of MFA.** `AuthnContextClassRef` is a configured label. Okta
  enforced MFA before issuing the assertion, but the app cannot verify from
  the assertion that it happened.
- **No encryption.** The assertion is readable by anyone who sees it, which is
  why the signature and the short validity window matter.

## Findings

1. The login is **IdP-initiated** (no InResponseTo).
2. Both the Response and the Assertion are signed with RSA-SHA256.
3. The SP checks Destination, Recipient, Audience, and the time window, but
   **does not verify the signature or check the Issuer yet** (Day 6b).
4. MFA is enforced by Okta, not provable from the assertion.
5. The first capture had no attributes. Okta moved SAML attribute statements
   from the Edit wizard to the Sign On tab ("Show legacy configuration"), so
   they have to be added there.

## AttributeStatement (extra facts)

Added after the first capture, which had no attributes.

| Attribute | Value | What it means |
|---|---|---|
| firstName | Alice | From the Okta profile |
| lastName | Rivera | From the Okta profile |
| email | alice@efren-tech.com | From the Okta profile |
| department | Engineering | From the Okta profile |
| groups | 	Engineering, Everyone | Every group Alice belongs to, from the regex filter |

An app can only make group-based decisions (for example, who gets admin
rights) if the groups are in the assertion. The `.*` filter sends every group.
That is convenient in a lab, but in production only the groups an app needs
should be sent, because the assertion tells the app about everything in it.

![Attributes in the assertion](../screenshots/day6-assertion-attributes.png)
