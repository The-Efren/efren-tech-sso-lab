# Day 1: Tenant, repository, and baseline

## Goal
Create the Okta org, secure the admin account, and set up the repo and
the baseline data that later results are measured against.

## What I did
1. Signed up for Okta at developer.okta.com.
2. Created the GitHub repo, folder structure, `.gitignore`, and README.
3. Built the baseline app inventory ([baseline-apps.csv](baseline-apps.csv)).

## Problems and decisions

### I first landed in Auth0, not Okta
The signup page offered several products and my first signup created an
Auth0 tenant. Auth0 targets customer-facing apps, while this project needs
Okta's workforce Admin Console (groups, app assignment, provisioning), so I
signed up again for the Okta Integrator Free Plan.

### Signup required a business email
Okta rejected my personal email domain ("Business email is required").
I registered a domain, set up a mailbox on it, and used that address to
sign up.

### Developer Edition no longer exists
Okta's old Developer Edition was replaced by the Integrator Free Plan.
Its limits shaped the lab: [list what you confirmed, such as the 10 active
user cap and the inactivity expiry shown on the signup form].

## Baseline (assumptions)
Eight fictional SaaS apps for a modeled ~50-person company. All figures are
labeled assumptions, since they will be compared with measured lab results.
Three apps will be integrated for real (SAML, OIDC, SCIM) and five are
modeled only.

## Evidence
<img width="1801" height="957" alt="day1-admin-console" src="https://github.com/user-attachments/assets/47d72317-e2b9-43f6-85d8-157f137e2d9d" />


## What I learned
- Okta requires a business email in order to sign up. This grants you a 10 user limit that you can use for learning. 
