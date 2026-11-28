# Project metrics: baseline vs. measured

## 1. Apps moved behind SSO and MFA

| Status | Count | Apps |
|---|---|---|
| Actually integrated and measured | 2 of 8 | Efren Tech CRM (SAML), Document Storage (OIDC) |
| Modeled only (not built) | 6 of 8 | HR Portal, Helpdesk Ticketing, Code Hosting, Accounting, Marketing Email, Team Chat* |

*Team Chat was built for SCIM provisioning testing (Days 2, 10, 11) but was
never wired up for SSO login itself — it demonstrates the provisioning side
of the project, not the authentication side.

**Both integrated apps enforce the same "Efren Tech MFA" authentication
policy** (Day 4), so for the users and apps actually tested, MFA is not
optional.

## 2. Password-reset tickets the change would eliminate (estimate)

From [`docs/baseline-apps.csv`](baseline-apps.csv), assuming a modeled
~50-person company:

- Total estimated resets across all 8 apps: **~243.5 per year**
- Estimated resets eliminated by the 2 apps actually moved behind SSO
  (CRM + Document Storage, serving Sales/Engineering and
  Engineering/Finance/HR respectively): a meaningful subset of that total,
  though a company-wide number would require moving the remaining 6 apps
  too.
- **This is a projection, not a measurement.** The lab validated the
  mechanism (SSO removes the need for a separate app password) on 2 real
  apps; the ticket-reduction number scales with however many apps a real
  deployment eventually covers.

## 3. Time from termination to access removal: manual vs. SCIM-automated

| | Manual (baseline assumption) | SCIM-automated (measured) |
|---|---|---|
| Time per app | ~5-15 minutes (assumption, see baseline CSV) | Seconds (confirmed, Day 11) |
| Requires a human to remember | Yes, for every connected app, every time | No — happens automatically when an admin deactivates the user once in Okta |
| Scales across apps | Linearly — more apps means more manual steps | Simultaneously — one deactivation reaches every SCIM-connected app at once |
| Failure mode | Silent: an app can simply be forgotten | Visible: logged in both Okta's System Log and the receiving app |

**This is the project's strongest, most directly measured finding.** Day 11
confirmed a real deactivation event processed by the SCIM test server
within the same second it was sent, and Day 10 confirmed this holds across
multiple users at once (7 users provisioned in roughly 90 seconds total,
with no manual step per user).

## Honest limitations

- Measured across 2 real SSO integrations and 1 real SCIM integration, not
  all 8 modeled apps — the baseline CSV's company-wide figures are
  projections built on these 3 real results, not independent measurements.
- The lab's SCIM test server uses in-memory storage (a deliberate
  simplification), which caused one reproducible failure mode (Day 11) not
  expected in a production target application with persistent storage.
- Okta's management API (Postman/curl) was descoped due to time
  constraints; all API-level interaction in this project instead happened
  through the SCIM server, the OIDC client's token/JWKS/userinfo calls, and
  Okta's own System Log UI.
- SAML's `AuthnContextClassRef` could not confirm MFA occurred; OIDC's
  `amr` claim could. This is a real, documented difference between the two
  protocols as implemented here, not a flaw in either standard.

## Bottom line

The project's central premise — that moving apps behind Okta SSO and SCIM
removes the password-reset and forgotten-offboarding problems — was
demonstrated, not just assumed, on two SSO integrations and one
provisioning/deprovisioning integration. The remaining scale (6 more apps,
a full company rollout) is a projection built on a real, working
mechanism, not a guess.
