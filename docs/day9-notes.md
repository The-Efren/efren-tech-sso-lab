# Day 9: Verifying OIDC tokens

## Goal
Move from reading the ID token's claims (Day 8) to actually verifying them:
check the signature against Okta's live JWKS, inspect the token visually in
jwt.io, and call /userinfo to compare a live API response against the token.

## Part A: jwt.io visual decode
Pasted a fresh ID token into jwt.io. Header:
```json
{
  "kid": "i0-hRyhPe2N7pXGXSz-a8G3dM4cG_L6ub83DVCEQB3Y",
  "alg": "RS256"
}
```
RS256 (RSA + SHA-256) matches the signing algorithm used by SAML's
assertions on Day 6. The `kid` identifies which of Okta's current signing
keys produced this token, since Okta rotates keys over time and a verifier
needs to know which public key to check against.

![jwt.io decode](../screenshots/day9-jwtio-decode.png)

## Part B: Real signature verification
Added JWKS-based verification to `oidc-sp/client.py` using PyJWT's
`PyJWKClient`, which fetches `{issuer}/v1/keys` live, finds the key matching
the token's `kid`, and checks the RS256 signature against it, together with
`audience` and `issuer` checks.

**Result: "Signature verified against Okta's JWKS: YES."**

This is the OIDC equivalent of the Day 6 SAML fix: Day 6 verified against a
certificate exported once to a file (`okta.pem`); OIDC instead fetches
Okta's public keys live on every verification, because Okta can rotate them
without notice.

![Verified tokens and userinfo](../screenshots/day9-tokens-verified.png)

## Part C: /userinfo
Called `/userinfo` with the access token as a bearer credential. The
response matched the ID token's claims exactly.

**Finding:** this is because both reflect the same requested scopes
(`openid profile email`), not because they're the same mechanism. The ID
token is a fixed, signed snapshot from the moment of login. `/userinfo` is a
live API call authenticated by the access token, and could be called again
later to get current profile data without requiring the user to log in
again, as long as the access token is still valid.

## Problems and debugging
Lost significant time to a sequence of file-editing mistakes rather than
logic errors:
1. A multi-step terminal instruction (a heredoc) was pasted into the Python
   file itself instead of being run as a shell command, producing a
   `NameError: name 'cat' is not defined` — the literal shell command had
   become the file's first line.
2. An earlier incremental edit left a `try:` block with inconsistent
   indentation (Python requires exact, consistent indentation, unlike many
   other languages).
3. Fixed by clearing the file entirely and pasting one complete, verified
   version, then checking it both by eye (`cat -n ... | head`) and with
   `python3 -m py_compile` before attempting to run it.

**Lesson:** when a file edit goes wrong more than once, stop patching
piece by piece and replace the whole file cleanly instead. Verifying syntax
before running (`py_compile`) catches a mistake immediately, rather than
after the server fails to start.

## What I learned
- A JWT's header names the algorithm and the specific key used, because the
  signer may have more than one key and rotate them.
- OIDC signature verification is inherently dynamic (fetch keys live from
  JWKS); SAML verification in this lab was static (one certificate file
  exported once). Both check the same underlying idea: does this signature
  match a key the IdP actually controls.
- A token's claims and an API call like /userinfo can return identical data
  while serving different purposes: one is a fixed snapshot, the other is
  repeatable and live.
