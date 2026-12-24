# 0002. Prompt guards fail closed

Status: accepted

## Context
Three guard layers run before any model call: KrakenD's default guards (prompt injection, jailbreaks,
exfiltration), a regex guard for wallet-specific abuse (limit and refund overrides), and a classifier
service that scores social engineering (account takeover, other customers' data).
A classifier is a network dependency. When it is down, the gateway must pick a side.

## Decision
`on_failure_block: true`. If the classifier cannot answer, the prompt is blocked.

## Consequences
* A classifier outage becomes an assistant outage, visible at once on the dashboard
  ("Prompts blocked by guards") instead of a silent gap in protection.
* For a wallet, an unavailable assistant is cheaper than one social-engineered transfer. A product with
  lower stakes could choose `false` and alert on it; the setting is one line.
* Blocked prompts return a 500 with an empty body: the caller does not learn which guard fired, so it
  cannot tune an attack against it. The reason is in the gateway log and the guard metric.
* Proven by "Classifier down, harmless prompt" (blocked) and the three attack scenarios.
