# Day 5: SAML integration (setup)

## Goal
Put a first app behind Okta SSO and MFA using SAML 2.0, and understand how
each configuration field affects what the service provider receives.

## What I built
A minimal SAML service provider (`saml-sp/sp.py`) for a fictional "Efren Tech
CRM" app. It receives the SAMLResponse, decodes it, runs validity checks,
and displays what Okta asserted. It runs in GitHub Codespaces on port 8001.
**It does not verify the XML signature yet** (added on Day 6), so it is a lab
tool only and must not be used to protect anything real.

## How the login travels
Okta never contacts the app directly. The browser carries the assertion:
1. The user clicks the app tile and Okta authenticates them (password, MFA).
2. Okta returns a page with a hidden form containing the signed assertion.
3. The browser POSTs that form to the Single sign-on (ACS) URL saved in Okta.
4. The service provider validates the assertion and starts a session.

## Okta configuration

| Field | Value | Why it matters |
|---|---|---|
| Single sign-on URL (ACS) | SP address + `/saml/acs` | Where the browser delivers the assertion |
| Recipient / Destination | Same as ACS | The SP rejects assertions addressed elsewhere |
| Audience URI (SP Entity ID) | `https://efren-tech.com/crm` | Binds the assertion to this one app |
| Name ID format | EmailAddress | The identifier the SP receives for the user |
| Application username | Email | Which Okta field fills the Name ID |
| Attribute statements | firstName, lastName, email, department | Email |
| Group attribute statement | `groups` | groups |

Assigned groups: Engineering and Sales. Finance is intentionally not assigned,
as a negative test.

![SAML saved settings](../screenshots/day5-saml-saved-settings.png)

## MFA policy attached
The "Efren Tech MFA" authentication policy from Day 4 is attached to this app,
which makes it the first app behind SSO and MFA.


![Policy attached](../screenshots/day5-saml-policy-attached.png)

## Test results

| User | Group | Result |
|---|---|---|
| alice | Engineering | Saw the CRM tile, passed MFA, reached the SP |
| dana | Finance | No CRM tile on the dashboard |

The SP's checks table: Status, Destination, Recipient, Audience, and the
validity window all passed. The signature row failed by design, because the
SP does not verify signatures yet.

![SP checks](../screenshots/day5-sp-checks.png)
![Dana dashboard](../screenshots/day5-dana-no-tile.png)

## Troubleshooting: 405 Method Not Allowed
After Alice's first login attempt the SP returned a 405. The server log showed
`POST / 405`, and DevTools confirmed the browser posted to `/`. The saved
Recipient and Destination URLs in Okta ended at `/`, with no `/saml/acs`.
The SP has a POST handler only at `/saml/acs`, and `/` accepts only GET, so
Flask returned 405, meaning the path exists but not for that method. Pasting
the URL in a browser worked, because an address bar sends a GET. Correcting
the Single sign-on URL and finishing the edit wizard fixed it.


**Lesson:** compare the saved value on each side, not the value I remember
typing. A 404 means the path doesn't exist, and a 405 means the path exists
but the method is wrong.

## Observations
- Okta's console shows the active-user count (9 of 10), which confirms how the
  cap is displayed.
- The saved settings show Response and Assertion both signed (RSA-SHA256),
  and the assertion is not encrypted, so it is readable in a tracer.
- SAML attribute statements are not in the Edit SAML wizard in this org's
  console version. They are on the Sign On tab under "Show legacy
  configuration." Tutorials written for the older wizard point to the wrong
  place, which cost time during setup.

