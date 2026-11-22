# Day 8: OIDC setup — Authorization Code + PKCE

## Goal
Put a second app behind Okta SSO using OIDC instead of SAML, understand the
Authorization Code + PKCE flow end to end, and compare what OIDC's tokens
reveal against what SAML's assertions revealed.

## What I built
A minimal OIDC client (`oidc-sp/client.py`) for a fictional "Document
Storage" app. It implements:
- `/login`: generates a PKCE verifier/challenge pair and a nonce, then
  redirects the browser to Okta's authorization endpoint.
- `/callback`: receives the authorization code, checks the `state` value
  against CSRF, exchanges the code for tokens via a direct server-to-server
  POST (including the PKCE verifier and client secret), and displays the
  decoded ID token and raw access token.

Config (Client ID, Client Secret, Issuer URL, redirect URI) is kept in
`oidc-sp/.env`, loaded with python-dotenv, and excluded from the repo via
`.gitignore`.

## The flow, step by step
1. User clicks "Log in with Okta" on the app.
2. App redirects to Okta's `/v1/authorize` endpoint with a PKCE code
   challenge, a `state` value, and a `nonce`.
3. Okta authenticates the user (password + MFA, per the attached
   authentication policy) and redirects back to the app's `/callback`
   with a short-lived authorization code.
4. The app checks `state` matches what it sent, then calls Okta's
   `/v1/token` endpoint directly (server-to-server, not through the
   browser) with the code, the PKCE verifier, and the client secret.
5. Okta returns an ID token and access token as JSON.
6. The app decodes the ID token to display its claims. **Signature
   verification against Okta's JWKS is deferred to Day 9.**

## Okta configuration
- App type: OIDC, Web Application, Authorization Code grant, Okta-managed
  client ID (not CIMD).
- Redirect URI: the Codespaces port 8002 address + `/callback`.
- Assigned to: Engineering, Finance, HR groups.
- Authentication policy: Efren Tech MFA (same policy as the SAML app),
  making this the second app behind SSO + enforced MFA.
- **A new requirement discovered today:** the default authorization server
  had no Access Policy configured, which blocks every client regardless of
  app assignment. Created one scoped to all clients, with a rule allowing
  the Authorization Code grant type.

## Result: decoded ID token claims
| Claim | Value | Notes |
|---|---|---|
| sub | 00u19wru71qzgdMv9698 | Okta's stable internal ID, not the email |
| name / email | Alice Rivera / alice@efren-tech.com | From profile/email scopes |
| aud | 0oa1a6skra9Xj1xoA698 | This app's Client ID; ties the token to this app |
| iat / exp | 2026-11-22 20:45:38 to 21:45:38 UTC | 1-hour validity window |
| amr | ['mfa', 'otp', 'pwd', 'okta_verify'] | See finding below |
| nonce | matched what was sent | Confirms no replay |
| at_hash | present | Lets the client verify the access token matches |

## Finding: OIDC's amr claim proves MFA in a way SAML's AuthnContextClassRef did not
On Day 6, SAML's `AuthnContextClassRef` only reported a configured label
(`PasswordProtectedTransport`) regardless of whether MFA actually occurred,
so the SP could not verify MFA from the assertion alone. OIDC's `amr`
(Authentication Methods References) claim is different: it lists every
method actually used for this specific login — here, `mfa`, `otp`, `pwd`,
and `okta_verify` all appear, which is a genuine, itemized record. This is
a real capability difference between the two protocols worth noting for
any app that needs to confirm MFA was used, not just assume it.

## Finding: token lifetimes differ sharply from SAML
The ID token here is valid for a full hour. The SAML assertions from Day 5
were valid for only 5 minutes. A shorter window limits how useful a stolen
token is if intercepted; a longer window reduces how often a client must
re-authenticate. Which is "better" depends on what's being protected — this
is a deliberate design trade-off, not a flaw in either protocol.

## Problems and debugging

| Issue | Cause | Fix |
|---|---|---|
| Visiting the app's base URL loaded `/callback` and showed "No authorization code received" | Browser had cached/was pointed at the `/callback` path from earlier testing | Typed the bare root address manually in a fresh window |
| `invalid_scope` error from Okta on first login attempt | Requested a `groups` scope, which is not a standard OIDC scope and wasn't configured as a custom scope on the authorization server | Removed `groups` from the requested scope list (`openid profile email` only); group claims can be added via a custom Claim instead of a scope |
| "You are not allowed to access this app" for both test users | The default authorization server had zero Access Policies, which blocks every client from obtaining tokens regardless of app assignment | Created an Access Policy on the default authorization server, scoped to all clients, with a rule allowing the Authorization Code grant |

## What I learned
- OIDC's trust handoff happens in two stages: a browser-carried code, then a
  direct server-to-server exchange for the real tokens. SAML's assertion is
  delivered in one step, entirely through the browser.
- PKCE proves the app completing the token exchange is the same one that
  started the login, without needing a pre-shared secret visible to the
  browser.
- App assignment and an authorization server's Access Policy are two
  separate gates. Both must allow access, or every user is blocked
  identically, which can look like a user-specific problem when it isn't.
- Not all OIDC claims are available through scopes; some require explicit
  configuration on the authorization server (custom scopes or claims).
