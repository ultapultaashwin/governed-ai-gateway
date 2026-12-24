# 0001. The gateway holds the only vendor key

Status: accepted

## Context
Support apps and agents need an LLM. If each app holds a vendor API key, the key spreads to every team,
rotating it means redeploying every client, and removing one person's access means rotating it for everyone.

## Decision
Users authenticate to the gateway with their own short-lived JWT (endpoint level, `auth/validator`).
Only the gateway holds the vendor key (provider level, `ai/providers` credentials, read from
`PREMIUM_VENDOR_KEY` at render time; the template fails to render without it).
KrakenD forwards no client header to a backend unless it is listed in `input_headers`, and
`Authorization` is never listed.

## Consequences
* Removing a user's access is an identity-provider change (role or account), not a key rotation.
* Rotating the vendor key touches one secret and no client.
* Proven by scenario "Vendor credentials isolated from users": the vendor stand-in counts any JWT it
  receives and any call with a wrong key; both stay at 0 for the whole run.
