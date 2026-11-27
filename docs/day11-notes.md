# Day 11: Deprovisioning

## Goal
Confirm SCIM deprovisioning works reliably: deactivating a user in Okta
results in the connected app reflecting that change automatically, without
any manual step in the target app.

## Approach
Originally planned as a repeated, stopwatch-timed measurement across 5
users to produce a precise average. Simplified to a qualitative
confirmation instead: the mechanism matters more for this project's
argument than a specific number of seconds, and the evidence already
gathered (Day 10's batch timestamps, and this day's clean single-user
test) is sufficient to support the claim.

## What happened

### A real bug, found and explained
An initial deactivation attempt on Ben returned a 404. The SCIM test
server stores users in memory only (no database, no file), a deliberate
simplification from Day 2. Between Day 10 and Day 11, the codespace or
server process had restarted at least once, which cleared the in-memory
user list — so Okta still remembered Ben's ID from his original creation,
but the server no longer recognized it.

**Fix:** unassigned and reassigned all five groups on the Team Chat (SCIM)
app, which caused Okta to re-run its existence checks and re-provision
every user fresh in the current server session (including an unexpected
side effect: Ben was briefly reactivated as part of the bulk re-push,
since Okta still considered him an active, assigned user).

### The clean result
With users freshly provisioned, deactivating Ben again succeeded
immediately:
```
REQUEST  PATCH /scim/v2/Users/a8f053c8-060a-40c9-864a-728483cade2f
         body={"Operations":[{"op":"replace","value":{"active":false}}]}
USER DEACTIVATED userName=ben@efren-tech.com id=a8f053c8-...
RESPONSE 200
```
The request and the server's processed-deactivation log line landed in the
same millisecond.

## Findings

1. **SCIM deprovisioning is fast and automatic once the connection is
   live.** No step in the target app required a human to notice someone
   left; Okta pushed the deactivation the moment an admin deactivated the
   user.
2. **This lab's in-memory storage is a known limitation, not a SCIM
   limitation.** A real target application would persist users in an
   actual database, so this specific 404 would not occur in production.
   It's a good illustration of the gap between a minimal test harness and
   a real system, worth stating plainly rather than hiding.
3. **Comparison to the manual baseline (from `docs/baseline-apps.csv`):**
   manual offboarding assumed several minutes per app, and depends
   entirely on an administrator remembering to act in every connected
   app. SCIM-automated deprovisioning happens within seconds of the action
   in Okta, for every SCIM-connected app simultaneously, with no
   per-app manual step.

## What I learned
- SCIM's PATCH-to-deactivate pattern (seen first on Day 2, now reproduced
  cleanly here) is reliable and fast when the connection between IdP and
  SP is live.
- A minimal test server's storage choices (in-memory vs. persistent) can
  introduce failure modes that look like protocol bugs but are actually
  environment artifacts — worth distinguishing clearly in any write-up.
