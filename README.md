# Efren Tech SSO Federation Lab

A hands-on lab integrating Okta with SAML, OIDC, and SCIM.

## Business problem
Efren Tech staff manage separate passwords for each SaaS app, driving
help-desk resets and password reuse. When someone leaves, their accounts
in those apps linger because offboarding is manual.

## Success metrics
- Apps moved behind SSO and MFA
- Estimated password-reset tickets eliminated
- Time from termination to access removal: manual vs. SCIM-automated

## Status
Day 1: tenant, repo, and baseline set up.

## Contents
- `docs/`: flow write-ups
- `screenshots/`: evidence
- `postman/`: Okta API collection
- `scim-server/`: SCIM test server
