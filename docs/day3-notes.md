# Day 3: Users, groups, and the user cap

## Goal
Build the identity model (users and groups) that later MFA, SAML, OIDC,
and SCIM work depends on, and test how the Integrator Free Plan user cap
behaves.

## Groups created
Engineering, Finance, HR, Sales, Contractors.
Groups do not count toward the user cap. Applications and policies will
be assigned to groups, not to individuals, so group membership is the
on/off switch for access.

![Groups](../screenshots/day3-groups.png)

## Users created
Eight lab users plus the admin account = 9 active users, leaving one slot
free. See [roster.csv](roster.csv). All users are fictional. Passwords were
set by the admin and stored in a password manager, not in this repo.

![People](../screenshots/day3-people.png)

### Why Hana is in a separate group
Hana is a contractor with temporary access. A dedicated Contractors group
lets me apply different policies to temporary workers and gives a single,
obvious place to remove access when a contract ends, even if her day-to-day
work resembles Engineering's.

## User cap experiment

| Step | Action | Result |
|---|---|---|
| 1 | Looked for a user counter in the Admin Console | 10 user limit |
| 2 | Created temp1 (10th active user) | no errors |
| 3 | Created temp2 (11th) | Refused: Free Plan 10 user limit reached |
| 4 | Deactivated temp1 | Allowed me to provision temp2 |
| 5 | Created temp2 again | Successful after deactivated temp1 |
| 6 | Deleted temp users | 9/10 active users |

![Cap error](../screenshots/day3-cap-error.png)

### Conclusion
[If step 5 succeeded: Deactivated users do not count toward the active-user
cap, so deprovisioning tests can be repeated by creating and deactivating a
test user. If it failed: describe what happened and how the testing plan
will change.]

## Observations
- [Anything surprising: field names that differed, steps that took longer
  than expected, etc.]
