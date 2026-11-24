# OIDC flow: Efren Tech Document Storage

## What OIDC solves
Like SAML, OIDC lets Okta authenticate a user once and vouch for them to an
app, without the app seeing the user's password. OIDC does this through a
sequence of HTTP calls and JSON tokens instead of a single signed XML
document delivered by the browser.

## The actors
- **Identity Provider (IdP):** Okta's authorization server.
- **Client:** the app (here, a fictional Document Storage app).
- **The browser:** carries only a short-lived authorization code, not the
  final tokens.

## Step by step (Authorization Code + PKCE, as built)

1. **User clicks "Log in with Okta."**
   The app generates a PKCE verifier/challenge pair, a `state` value (CSRF
   protection), and a `nonce` (replay protection for the ID token), and
   redirects the browser to Okta's `/v1/authorize` endpoint with the
   challenge and these values.

2. **Okta authenticates the user.**
   Enforced by the same "Efren Tech MFA" authentication policy used for the
   SAML app.

3. **Okta redirects the browser back to the app's `/callback`** with a
   short-lived, single-use authorization code, and the `state` value
   unchanged.

4. **The app checks `state` matches what it sent.** If not, the request is
   rejected as a possible forgery.

5. **The app exchanges the code for tokens, server-to-server.**
   A direct HTTPS POST to Okta's `/v1/token` endpoint, with the code, the
   client secret, and the original PKCE verifier. Only the client that
   generated that verifier can complete this step, since Okta stored only
   its hashed form in step 1.

6. **Okta returns an ID token and an access token as JSON.**

7. **The app verifies the ID token's signature** against Okta's public keys,
   fetched live from the JWKS endpoint (`/v1/keys`), using the `kid` in the
   token's header to select the right key. It also checks `audience` and
   `issuer`.

8. **The app checks the `nonce` inside the verified token** matches the one
   it generated in step 1, confirming the token is fresh.

9. **(Optional) The app calls `/userinfo`** with the access token as a
   bearer credential, as a live, repeatable check of the user's current
   profile.

## Why two trips instead of one
SAML delivers a finished, signed document through the browser in a single
step. OIDC splits delivery into a public leg (the browser carries only a
disposable code) and a private leg (the app and Okta exchange the actual
tokens directly, server-to-server). This keeps the valuable tokens out of
the browser's reach.

## PKCE, state, and nonce: three similar-looking values, three jobs
- **PKCE verifier/challenge:** proves the app completing the token exchange
  is the same one that started the flow.
- **state:** protects against CSRF, confirming the callback belongs to a
  flow this browser actually started.
- **nonce:** embedded inside the returned ID token, confirming the token is
  tied to this specific login attempt and not replayed from an earlier one.

## Findings from this build
1. **`amr` beats SAML's AuthnContextClassRef.** The ID token's `amr` claim
   (`['mfa', 'otp', 'pwd', 'okta_verify']`) is a genuine, itemized record of
   the authentication methods used. SAML's `AuthnContextClassRef` in this
   lab was only a configured label and could not confirm MFA occurred. See
   [`docs/day8-notes.md`](day8-notes.md).
2. **Two independent access gates exist, and both must allow access.** App
   assignment controls who can launch the app; the authorization server's
   own Access Policy controls whether the client can get tokens at all. A
   missing Access Policy blocked every user identically, which looked like
   a user-specific problem until traced to the server level.
3. **Signature verification is dynamic in OIDC, static in this lab's SAML
   setup.** OIDC fetches Okta's current public keys live via JWKS on every
   check; the SAML SP checked against one certificate exported to a file.
   Full result: [`docs/day9-notes.md`](day9-notes.md).
4. **Token lifetimes differ sharply between the two protocols.** This
   lab's OIDC ID token was valid for 1 hour; the SAML assertions were valid
   for 5 minutes. Shorter windows limit the value of a stolen credential;
   longer windows reduce how often a client must re-authenticate.

## Result
The Document Storage app is the second app in this lab behind SSO and
enforced MFA, with its tokens genuinely verified against Okta's live keys
rather than merely decoded.
