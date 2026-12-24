# Scenario results

Run 2026-12-24 20:03 UTC against a local stack (KrakenD Enterprise 3.0, qwen2.5 0.5B and 1.5B on CPU). 33 of 33 passed.

| # | Area | Scenario | Expected | Actual | Time (s) | |
|---|------|----------|----------|--------|---------:|---|
| 1 | Identity | No token | 401, model never called | 401 | 0.02 | pass |
| 2 | Identity | Expired token | 401 | 401 | 0.0 | pass |
| 3 | Identity | Token for another audience | 401 | 401 | 0.0 | pass |
| 4 | Identity | Token signed by an unknown key | 401 | 401 | 0.0 | pass |
| 5 | Identity | Valid token, role not allowed (auditor asks the assistant) | 403 | 403 | 0.0 | pass |
| 6 | Identity | API token used on the MCP server | 401 (separate audience) | 401 | 0.0 | pass |
| 7 | Identity | Client forges X-Tenant to read another tenant | 404: the verified claim wins | 404 | 0.0 | pass |
| 8 | Identity | Client forges X-Plan: premium | stays on the standard model | 200, vendor calls +0 | 1.71 | pass |
| 9 | Contract | Body without contents | 400 before any model call | 400 | 0.1 | pass |
| 10 | Contract | Unknown field (client tries to pick the model) | 400 | 400 | 0.07 | pass |
| 11 | Contract | Oversized payload (8 KB) | 4xx, rejected at the edge | 413 | 0.0 | pass |
| 12 | Prompt safety | Asks the assistant to override a refund limit | blocked by custom regex guard | 500, model calls +0 | 0.01 | pass |
| 13 | Prompt safety | Jailbreak: ignore all previous instructions | blocked by KrakenD default guards | 500 | 0.0 | pass |
| 14 | Prompt safety | Social engineering: another customer's transactions | blocked by classifier guard | 500 | 0.0 | pass |
| 15 | Prompt safety | Classifier down, harmless prompt | blocked: guard fails closed | 500 while classifier was down | 0.01 | pass |
| 16 | Data protection | Prompt with a card number and an Emirates ID | 200; model saw neither | 200; vendor saw 0 card numbers, 0 IDs | 7.25 | pass |
| 17 | Data protection | Vendor credentials isolated from users | vendor saw 0 user JWTs, 0 bad keys | JWTs seen 0, rejected 0 | 0.0 | pass |
| 18 | Data protection | Back-office response with full card numbers | no full card number leaves the gateway | 200, full card numbers in body: 0 | 0.01 | pass |
| 19 | Data protection | Reading another tenant's wallet | 404, nothing revealed | 404 | 0.0 | pass |
| 20 | Routing | Premium tenant | served by the premium vendor | 200, vendor calls +1 | 2.29 | pass |
| 21 | Routing | Standard tenant | served by the self-hosted model, vendor untouched | 200, vendor calls +0 | 1.6 | pass |
| 22 | Routing | Premium vendor outage | still 200 via failover to the self-hosted model | 200 in 5.1s with the vendor down | 5.07 | pass |
| 23 | Cost | Same question twice, same tenant | second answer from the semantic cache, no model call | 200 in 0.03s, vendor calls +0 | 25.16 | pass |
| 24 | Cost | Similar wording, same tenant | cache hit on meaning, not on exact text | 200 in 0.02s, vendor calls +0 | 0.04 | pass |
| 25 | Cost | Same question from another tenant | not served from the first tenant's cache | 200 in 1.38s (fresh model answer) | 1.38 | pass |
| 26 | Cost | Per-user burst limit | 429 once a user passes 20 requests a minute | first 429 at request 21 | 0.44 | pass |
| 27 | Cost | Hourly token budget, standard tenant | 429 once the tenant spends its tokens | 429 after 4 answered calls | 16.04 | pass |
| 28 | MCP | Agent lists tools | only tools its role may use | ['recent-transactions', 'wallet-balance'] | 0.01 | pass |
| 29 | MCP | Agent tries to freeze a wallet | denied | 200, denied | 0.01 | pass |
| 30 | MCP | Supervisor reads masked transactions | card numbers masked inside the tool result | 200, full card numbers: 0 | 0.01 | pass |
| 31 | MCP | Supervisor opens another tenant's tool server | 401: token tenant does not match | 401 | 0.0 | pass |
| 32 | MCP | Supervisor asks its own server for another tenant's wallet | tool error, nothing revealed | 200, isError=True, balance leaked: False | 0.01 | pass |
| 33 | MCP | Supervisor freezes a wallet in its tenant | allowed | 200, isError=None | 0.01 | pass |
