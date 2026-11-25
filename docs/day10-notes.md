# Day 10: SCIM provisioning at scale

## Goal
Move beyond a single test user (Day 2) and confirm SCIM provisioning works
correctly when whole groups are assigned at once, the way a real company
would actually roll it out.

## What I did
Brought the Day 2 SCIM server back up (same bearer token, updated Base URL
to match the current Codespaces forwarded address), reconnected it in
Okta, and assigned all five lab groups (Engineering, Finance, HR, Sales,
Contractors) to the Team Chat (SCIM) app in one action.

## Result
- 7 new users were created via SCIM (`POST /scim/v2/Users`), confirmed by
  `grep -c "USER CREATED" scim-server/scim-requests.log` returning 8 total
  (7 new + Alice, who already existed from Day 2's single-user test).
- Okta's System Log independently confirms exactly 7 "Successfully pushed
  new user account to app" events, all marked SUCCESS, with timestamps
  matching the server log.
- Before each create, Okta sent a `GET .../Users?filter=userName eq ...`
  existence check. For Alice, this check found an existing match and no
  duplicate `POST` was sent — confirming SCIM create is idempotent in this
  setup.

![Assignments](../screenshots/day10-scim-assignments.png)
![System Log](../screenshots/day10-system-log-provisioning.png)
![Server log](../screenshots/day10-server-log-bulk-create.png)

## Findings

1. **Provisioning isn't evenly paced.** Gaps between users in the log
   ranged from under a second (Chloe and Ben arrived almost simultaneously)
   to over ten seconds (Hana to Gus). Okta appears to batch or parallelize
   parts of a bulk assignment rather than processing strictly one user at
   a fixed interval. This matters for Day 11's timing test: a single
   measurement could be misleadingly fast or slow, so repeating the test
   matters more than trusting one run.

2. **Okta can push generated passwords to provisioned apps.** Each create
   request included a `"password"` field with a randomly generated value
   (Okta generates this for apps that need local credentials). This is a
   different provisioning pattern from the SAML and OIDC apps built on
   Days 5-9, where no password ever left Okta at all. Worth noting as a
   genuine architectural difference: SCIM-provisioned apps may still hold
   a password, even though the user authenticates through Okta for SSO
   apps.

3. **Two independent logs agreeing is strong evidence.** Okta's System Log
   (the IdP's record of what it sent) and the SCIM server's own request
   log (the SP's record of what it received) matched exactly in count and
   timing. Cross-checking both sides is more convincing than trusting
   either log alone.

## What I learned
- SCIM's existence check before creation prevents duplicate accounts when
  a user is added to a newly-assigned group but was already provisioned
  through an earlier, separate assignment.
- A bulk group assignment is the realistic way provisioning actually
  happens in a company (new hire added to a department group, not
  assigned to each app individually).
