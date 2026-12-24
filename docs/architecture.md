# Architecture

## Components

| Service | Image | Role |
|---|---|---|
| gateway | krakend/krakend-ee:3.0 | Every control in this repository |
| idp | python:3.12-alpine | Serves the JWK set minted by `scripts/mint.sh` |
| vendor | python:3.12-alpine | Paid LLM vendor stand-in: checks its API key, counts what it sees, forwards to qwen2.5 1.5B, has an outage switch |
| classifier | python:3.12-alpine | Prompt-risk scorer used by the classifier guard, with an outage switch |
| wallet-api | python:3.12-alpine | Back office with fictional wallets; returns full card numbers on purpose; writes an audit line per call |
| ollama | ollama/ollama:0.40.4 | Self-hosted models: qwen2.5 0.5B (standard) and 1.5B (behind the vendor) |
| redis | redis:8 | Rate limits, token budgets, semantic cache vectors |
| prometheus, grafana | profile `observability` | Metrics and the dashboard |

Memory is capped per container in `docker-compose.yml` (the gateway at 768 MB, Ollama at 3 GB).

## Controls on `POST /v1/assist`

1. **JWT**: signature against the JWK set, issuer, audience, expiry, role `support_agent` or
   `support_supervisor`. Claims `sub`, `tenant`, `plan` and `roles` become `X-User`, `X-Tenant`,
   `X-Plan` and `X-Role`, overwriting anything the client sent.
2. **Contract**: 4 KB body cap, JSON schema (`contents` required, `instructions` optional, nothing else).
3. **Burst limit**: 20 requests a minute per user, counted in Redis so it holds across gateway replicas.
4. **Prompt guards**: KrakenD defaults, the `no_limit_overrides` regex guard, the `account_takeover`
   classifier guard (fails closed).
5. **Token budget**: hourly tokens per tenant, by plan, weighted by the model's reported usage.
6. **Semantic cache**: nearest previous question of the same tenant within cosine distance 0.15.
7. **Masking**: the request body generator rewrites the prompt and sets default instructions.
8. **AI router**: `premium` plan to the vendor provider with failover to `standard`; everyone else to
   `standard`.

## `GET /v1/wallets/{id}/transactions`

JWT with any support or auditor role, tenant passed as `X-Tenant` from the token, back-office errors
passed through (404 for another tenant's wallet), response masked by the response body generator.

## `/mcp/<tenant>`

One MCP server per tenant (see ADR 0004), JWT for the MCP audience, JWT policy on the tenant claim,
tools filtered by role: `wallet-balance`, `recent-transactions` (all support roles) and `freeze-wallet`
(supervisors).
