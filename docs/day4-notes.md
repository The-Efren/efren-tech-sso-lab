# Day 4: MFA policies

## Goal
Require multi-factor authentication for Efren Tech users, with a stricter
rule for Finance, and understand how Okta's policy layers interact.

## The three policy layers

| Layer | What it controls | What I configured |
|---|---|---|
| Authenticator enrollment policy | Which authenticators users must or may enroll | Okta Verify required for all lab groups |
| Global session policy | How a user signs in to Okta itself | left at default |
| Authentication (app sign-in) policy | What each app demands at sign-in | "Efren Tech MFA" policy with a Finance rule and a catch-all |

The layers combine. A user can be blocked or prompted unexpectedly when one
layer overrides another, so a change in one place has to be checked against
the others.

## Design

| Group | Requirement | Reason |
|---|---|---|
| Everyone (catch-all) | Password + Okta Verify | Baseline MFA for all apps |
| Finance | Password + Okta Verify with user verification, prompted every sign-in | Financial data justifies a stricter rule |

One policy holds two rules. Rules are evaluated top to bottom and the first
match applies, so the Finance rule sits above the catch-all. If it sat below,
the catch-all would match every Finance user first and the stricter rule would
never run.

## Admin Console protection
Okta enforces MFA for the Admin Console. I confirmed the Admin App Policy rule
requires two factors and left it unchanged.

![Admin policy](../screenshots/day4-admin-policy.png)

## Authenticators
Okta Verify is the lab's authenticator. Email and phone authenticators were
not used, because the lab users' addresses are fictional and cannot receive
codes.

![Authenticators](../screenshots/day4-authenticators.png)

## Enrollment policy
"Efren Tech Enrollment" requires Okta Verify for [list groups]. The policy rule
allows enrollment when a required authenticator is missing, so new users are
prompted to enroll instead of being locked out.

![Enrollment policy](../screenshots/day4-enrollment-policy.png)

## Authentication policy
"Efren Tech MFA" has two rules, Finance strict first and the catch-all last.
[Describe exactly what you set for each: factors required, user verification,
re-authentication frequency. Note any option names that differed from the
documentation.]

![Authentication policy rules](../screenshots/day4-auth-policy-rules.png)

## Testing

| User | Group | What I observed |
|---|---|---|
| alice | Engineering | Prompts during sign-in were password then Okta Verify enrollment |
| dana | Finance | Prompts during sign-in were password then Okta Verify enrollment but it prompts every time since user is in Finance group |

![Alice sign-in](../screenshots/day4-alice-signin.png)
![Dana sign-in](../screenshots/day4-dana-signin.png)

The System Log recorded the factor challenges:

![System Log](../screenshots/day4-system-log-mfa.png)

## Open item
The authentication policy attaches to apps, not groups. I have not yet
attached it to an application. It will be attached to the SAML app on Day 5.

## Problems and observations
- No specific issues, had to reset each users passwords since I did not note them during original set up. I am intrigued by all the different policies and rules that can be set up for OKTA.

## What I learned
- I learned how in OKTA the top policy triumphs the bottom. It important to have different levels of restrictions based on the groups access to sensitive documents within an organization, for example finance versus engineering.
