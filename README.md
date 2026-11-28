# Efren Tech SSO Federation Lab

A hands-on identity lab for the fictional company **Efren Tech**, built on an Okta Integrator Free Plan org. It covers SAML, OIDC, and SCIM, and it measures the business impact of moving apps behind SSO and MFA.

## Project summary

This lab builds and tests the three protocols behind modern SSO/identity
management against a real Okta tenant: SAML (Days 5-7), OIDC (Days 8-9),
and SCIM provisioning/deprovisioning (Days 2, 10-11). Two fictional apps
were put behind real SSO + MFA, and automated deprovisioning was
demonstrated end to end. See [`docs/metrics.md`](docs/metrics.md) for the
full results against the original baseline. Day 12 (a Postman/API
collection) was descoped due to time; the project's API interaction
instead happened through custom Flask services acting as the SAML/OIDC/
SCIM endpoints themselves.

## Business problem

Efren Tech staff juggle separate passwords for each SaaS app. That drives help-desk password resets and password reuse. Worse, when someone leaves, their accounts in those apps linger because offboarding is manual and nobody remembers every app.

## Success metrics

| Metric | Baseline (assumption) | Result |
|---|---|---|
| Apps moved behind SSO + MFA | 0 of 8 | 2 of 8, measured — see [`docs/metrics.md`](docs/metrics.md) |
| Password resets per year the change could eliminate | ~243 (modeled) | Mechanism validated on 2 apps; company-wide figure remains a projection — see metrics.md |
| Termination to access removal in connected apps | ~80 min manual across 8 apps (modeled) | Seconds, automated via SCIM — measured, see metrics.md |

> The baseline figures are **assumptions** for a modeled company of roughly 50 staff, documented in [`docs/baseline-apps.csv`](docs/baseline-apps.csv). The lab itself runs with a small number of test users, and company-level numbers are extrapolations.

## Environment and constraints

- **Okta Integrator Free Plan.** It is capped at 10 active users, and it deactivates after 90 consecutive days of inactivity. The admin account counts as one user, so the lab uses a roster of up to 9 test users.
- **SCIM target:** a small Python/Flask SCIM 2.0 server I wrote (`scim-server/`), run in GitHub Codespaces. It logs every request as evidence.
- **Tools:** Okta Admin Console, GitHub Codespaces, Python 3, Postman/curl (planned), jwt.io (planned).

## Progress

- [x] **Day 1:** Okta org created, admin MFA enrolled, repo and baseline inventory set up
- [x] **Day 2:** SCIM feasibility confirmed end to end
- [x] **Day 3:** Test users, groups, user-cap check
- [x] **Day 4:** MFA policies
- [x] **Days 5-7:** SAML integration, assertion inspection, forgery + signature verification, flow write-up
- [x] **Days 8-9:** OIDC integration, PKCE, JWKS signature verification, flow write-up
- [x] **Days 10-11:** SCIM provisioning (bulk) and deprovisioning
- [ ] **Day 12:** Okta API collection (Postman) — descoped; see Project Summary
- [x] **Days 13-14:** Metrics and final write-up
- [x] **Stretch:** Federate Okta with Entra ID

## Findings so far 

### Okta tenant (Day 1)
The org is an Integrator Free Plan org, which replaced the old Developer Edition. Signing up required an email on a domain I own, since free email providers are rejected.

![Okta Admin Console](screenshots/day1-admin-console.png)

Admin account protected with MFA before building anything else:

![Admin MFA enrollment](screenshots/day1-admin-mfa.png)


### SCIM feasibility (Day 2)
I confirmed that provisioning actually executes in this org, not just that the settings exist. I wrote a minimal SCIM 2.0 server for a fictional "Team Chat" app and connected it through Okta's SCIM 2.0 Test App (Header Auth).

![SCIM app Provisioning tab](screenshots/day2-scim-provisioning-tab.png)

Okta's credential test against my server succeeded:

![Test API Credentials](screenshots/day2-scim-credentials-test.png)

Provisioning actions enabled (create, update attributes, deactivate):

![To App settings](screenshots/day2-scim-to-app-settings.png)

Assigning a user in Okta produced the expected requests on my server, a lookup followed by a create:

![Server log showing user creation](screenshots/day2-server-log-create.png)

The matching event on Okta's side, from the System Log:

![Okta System Log](screenshots/day2-okta-system-log.png)

**Troubleshooting note:** the first credential test failed with a 504 gateway timeout. That error means the request never reached an answering server, so it was a reachability problem, not a token problem (a wrong token would have returned a 401). Restarting the codespace and re-checking that the port was public fixed it.


### Identity model (Day 3)
Five groups (Engineering, Finance, HR, Sales, Contractors) and eight
fictional users, listed in [`docs/roster.csv`](docs/roster.csv). Apps and
policies are assigned to groups rather than individuals, so group
membership controls access. Contractors are kept in their own group so
temporary access can be managed and removed separately.

![Directory people](screenshots/day3-people.png)

**User cap finding:** The Integrator Free Plan refuses to create a user
once the active-user limit is reached, and the error tells the admin to
deactivate or delete a user first. Details in
[`docs/day3-notes.md`](docs/day3-notes.md).

![Cap error](screenshots/day3-cap-error.png)

### MFA policy design (Day 4)
Okta Identity Engine enforces MFA through three layers: an authenticator
enrollment policy, a global session policy, and per-app authentication
policies. I required Okta Verify for all lab groups and built one
authentication policy with two ordered rules, a stricter rule for Finance
above a catch-all for everyone else. Rule order matters because the first
matching rule wins. The policy will be attached to the SAML app on Day 5.
Details in [`docs/day4-notes.md`](docs/day4-notes.md).

![Authentication policy rules](screenshots/day4-auth-policy-rules.png)

### SAML integration (Day 5)
A first app, a fictional CRM, is now behind Okta SSO and the Efren Tech MFA
policy. Okta authenticates the user, and the browser delivers a signed
assertion to the app's ACS endpoint by an auto-submitted form POST. I wrote a
small service provider that decodes the assertion and checks Destination,
Recipient, Audience, and the validity window. Signature verification comes on
Day 6. Details in [`docs/day5-notes.md`](docs/day5-notes.md).

**Troubleshooting note:** the first login returned HTTP 405. The Single
sign-on URL saved in Okta pointed at the base address instead of
`/saml/acs`, so the browser posted to a path that accepts only GET.

![SP checks](screenshots/day5-sp-checks.png)

### SAML assertion inspection and signature verification (Day 6)
Captured and annotated a real SAML assertion field by field (see
[`docs/saml-assertion-annotated.md`](docs/saml-assertion-annotated.md)).
Then demonstrated why signature verification is essential: a forged
assertion (fabricated identity, fabricated group) was accepted by the SP
when only Destination, Audience, and timing were checked. After adding
real XML-signature verification and enforcing every check, the same
forged file was rejected with a 403, while a genuine login still passed
all six checks. Full details in
[`docs/day6-notes.md`](docs/day6-notes.md) and
[`docs/saml-forgery-finding.md`](docs/saml-forgery-finding.md).

![Forged assertion rejected](screenshots/day6-forged-rejected.png)

### OIDC integration (Day 8)
A second app, a fictional Document Storage service, is now behind Okta SSO
via OIDC (Authorization Code + PKCE), with the same enforced MFA policy
used for the SAML app. The decoded ID token's `amr` claim lists every
authentication method actually used (`mfa`, `otp`, `pwd`, `okta_verify`),
which is a meaningful improvement over SAML's `AuthnContextClassRef`, a
configured label that could not confirm MFA occurred. Token signature
verification against Okta's JWKS is Day 9's work. Details in
[`docs/day8-notes.md`](docs/day8-notes.md).

### OIDC token verification (Day 9)
Moved from decoding the ID token's claims to actually verifying them: the
signature now checks against Okta's live JWKS (not a static file, since
Okta rotates its signing keys), and a `/userinfo` call confirmed the
access token works as a live, repeatable credential, separate from the
fixed snapshot in the ID token. Full flow narrative in
[`docs/oidc-flow.md`](docs/oidc-flow.md).

![Verified tokens](screenshots/day9-tokens-verified.png)

### SCIM provisioning at scale (Day 10)
Assigned all five lab groups to the Team Chat (SCIM) app at once. Okta
correctly provisioned 7 new users (an 8th, Alice, already existed from
Day 2's single-user test and was correctly skipped via SCIM's existence
check). Okta's System Log and the SCIM server's own request log agree
exactly on count and timing. Details in
[`docs/day10-notes.md`](docs/day10-notes.md).

![System Log provisioning events](screenshots/day10-system-log-provisioning.png)

### SCIM deprovisioning (Day 11)
Confirmed deactivating a user in Okta is pushed to the connected app
automatically and quickly, with no manual step required in the target
app — directly addressing the project's core offboarding problem. Also
surfaced a real, explainable bug (a 404 caused by the test server's
in-memory-only storage losing state across a restart) and documented the
fix. Details in [`docs/day11-notes.md`](docs/day11-notes.md).

**Troubleshooting notes:** hit three distinct issues getting the flow
working — an invalid custom scope, and a completely missing Access Policy
on the authorization server, which blocked every user identically
regardless of app assignment.

### Entra ID federation (stretch goal)
Configured Microsoft Entra ID as an upstream SAML Identity Provider for
Okta, reusing the trust concepts from Days 5-6 against two real vendor
products. Resolved seven distinct real-world issues along the way,
including a certificate mismatch confirmed via PowerShell thumbprint
comparison, a NameID/account-matching conflict, and a JIT-vs-linking
misconfiguration that would have created duplicate accounts. Full
troubleshooting log in
[`docs/entra-federation.md`](docs/entra-federation.md).

## Repository layout

| Path | Contents | Status |
|---|---|---|
| `README.md` | Project overview, metrics, and findings | Done |
| `.gitignore` | Blocks tokens, secrets, and local environment files | Done |
| `docs/baseline-apps.csv` | Modeled app inventory behind the baseline metrics | Done |
| `docs/roster.csv` | The fictional lab users and their groups | Done |
| `docs/day1-notes.md` | Tenant setup, signup problems, baseline | Done |
| `docs/day2-notes.md` | SCIM feasibility check and the 504 troubleshooting | Done |
| `docs/day3-notes.md` | Users, groups, and the user-cap experiment | Done |
| `docs/day4-notes.md` | MFA policy layers, design, and test results | Done |
| `docs/day5-notes.md` | SAML setup, MFA attachment, and the 405 troubleshooting | Done |
| `saml-sp/sp.py` | SAML service provider test app (Flask); signature check added Day 6 | Done |
| `docs/saml-assertion-annotated.md` | Field-by-field annotation of Alice's SAML assertion | Done |
| `docs/day6-notes.md` | Assertion inspection, forgery test, and signature verification fix | Done |
| `docs/saml-forgery-finding.md` | Before/after security finding on signature verification | Done |
| `saml-sp/sp.py` | SAML SP with enforced checks and signature verification | Done |
| `okta.pem` | Okta's public signing certificate, used to verify assertions | Done |
| `docs/saml-flow.md` | Full SAML flow narrative, tying together Days 5-6 | Done |
| `docs/day8-notes.md` | OIDC Authorization Code + PKCE setup and debugging | Done |
| `oidc-sp/client.py` | OIDC client implementing Authorization Code + PKCE | Done |
| `docs/day9-notes.md` | JWKS signature verification, jwt.io decode, /userinfo | Done |
| `docs/oidc-flow.md` | Full OIDC flow narrative, tying together Days 8-9 | Done |
| `oidc-sp/.env` | Client ID/Secret/Issuer config (not committed) | Done (gitignored) |
| `docs/day10-notes.md` | Bulk SCIM provisioning across 5 groups, 7 new users | Done |
| `docs/day11-notes.md` | SCIM deprovisioning confirmation and the in-memory storage finding | Done |
| `docs/scim-flow.md` | SCIM provisioning and deprovisioning write-up | Done |
| `docs/metrics.md` | Baseline vs. measured results | Done |
| `docs/metrics.md` | Final baseline-vs-measured results and honest limitations | Done |
| `screenshots/` | Evidence for each flow, named by day | Done|
| `scim-server/server.py` | The SCIM 2.0 test server (Flask) | Done |
| `scim-server/scim-requests.log` | Request log from the server | Done |
| `docs/entra-federation.md` | Entra ID ↔ Okta SAML federation setup and 7 resolved issues | Done |


## Running the SCIM server

1. Install Flask: `pip install flask`
2. Generate a token and keep it in a password manager: `python3 -c "import secrets; print(secrets.token_urlsafe(32))"`
3. Export it for the session: `export SCIM_TOKEN='<your-token>'`
4. Start the server: `python3 scim-server/server.py`
5. Make port 8000 public, and use the forwarded address plus `/scim/v2` as the Base URL in Okta. In Okta, set the API Token field to `Bearer <your-token>`.

**Never commit the token.** The server reads it from an environment variable so it is never in the code. Set the port back to private and stop the codespace when finished.

## Security notes

- No secrets, tokens, or real org identifiers are stored in this repository.
- Screenshots are cropped or blurred where they would reveal tenant identifiers.
- All users, emails, and apps are fictional.
