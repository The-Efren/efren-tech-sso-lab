# Day 2: SCIM feasibility check

## Goal
Confirm that provisioning actually executes in this org, not just that the
settings page exists, before investing in the rest of the lab.

## What I built
A minimal SCIM 2.0 server (`scim-server/server.py`) for a fictional "Team
Chat" app. It authenticates a bearer token, stores users in memory, and logs
every request to `scim-server/scim-requests.log`. It runs in GitHub
Codespaces. Okta connects to it through the SCIM 2.0 Test App (Header Auth).

## Where the Base URL and token come from
Okta is the SCIM client and my server is the SCIM server. The Base URL is my
server's public address plus `/scim/v2`, and the token is a random secret I
generated. The server reads it from an environment variable, so it is never
committed to the repo.

## Results
- Assigned a test user to the app in Okta.
- Server received a lookup (`GET /Users?filter=userName eq ...`) followed by
  a create (`POST /Users`), then logged `USER CREATED`.
- Matching provisioning event visible in Okta's System Log.

<img width="997" height="178" alt="day2-okta-system-log" src="https://github.com/user-attachments/assets/078b355a-f3f6-4702-81e4-5215de104902" />


## Troubleshooting: 504 gateway timeout
The first credential test failed with a 504. That error means the request got
no answer in time, so it was a reachability problem, not a token problem (a
wrong token would have returned 401 and an `AUTH FAILED` line in my log).
Restarting the codespace and confirming the port was public fixed it.

## What I learned
- Okta is the client and the app is the server in SCIM.
- Okta checks whether a user exists before creating one.
- If the server isnt running, OKTA will fail to assign the app to the user. 
