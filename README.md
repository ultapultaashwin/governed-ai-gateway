# Governed AI gateway

[![ci](https://github.com/ultapultaashwin/governed-ai-gateway/actions/workflows/ci.yml/badge.svg)](https://github.com/ultapultaashwin/governed-ai-gateway/actions/workflows/ci.yml)

A wallet support assistant and the tools its AI agents use, behind one gateway that decides
**who may ask, what may be asked, what the model may see, which model answers, and what it may cost.**

Built on KrakenD Enterprise 3.0 AI Gateway features, with local models, a local identity provider and
fictional data. Every control is exercised by an end-to-end scenario: **33 scenarios, all passing**
([latest run](results/RESULTS.md)).

![Gateway dashboard: tokens by model, cache hit ratio, blocked prompts, traffic and latency](docs/img/grafana-dashboard.png)

## Why

When teams wire LLMs straight into their apps, the same problems show up every time: vendor keys in
every client, card numbers in prompts, no limit on spend, and agents with more tool access than the
person behind them. This repository puts those decisions in one place, as reviewed configuration,
and proves each one with traffic.

## What the gateway enforces

| Control | How | Proven by |
|---|---|---|
| Identity | JWT (RS256, JWK set, issuer, audience, expiry) and roles on every endpoint; separate audience for agent tools | 8 identity scenarios |
| Request contract | JSON schema, no unknown fields, length caps, 4 KB payload cap | 3 contract scenarios |
| Prompt safety | KrakenD default guards, a custom regex guard, a classifier guard that **fails closed** | 4 prompt-safety scenarios |
| Data protection | Card numbers and Emirates IDs masked **before** the model; card numbers masked in every back-office response | 4 data-protection scenarios |
| Vendor isolation | Only the gateway holds the vendor key; the vendor never sees a user token | counters on the vendor stand-in |
| Tenancy | Verified tenant claim to the back office; one MCP server per tenant | REST and MCP scenarios |
| Routing and resilience | Premium tenants on the larger vendor model with failover to the self-hosted one | 3 routing scenarios |
| Cost | Semantic cache per tenant, per-user burst limit, per-tenant hourly token budget | 5 cost scenarios |
| Agent tools (MCP) | Tools filtered by role; only supervisors can freeze a wallet | 6 MCP scenarios |
| Observability | OpenTelemetry metrics, Prometheus, a provisioned Grafana dashboard | the image above |

## Architecture

```mermaid
flowchart LR
    subgraph Clients
      A[Support app<br/>agents and supervisors]
      G[AI agent<br/>MCP client]
    end
    IDP[(Identity provider<br/>JWK set)]
    subgraph GW[KrakenD Enterprise AI gateway]
      direction TB
      V[JWT validation and roles] --> S[Schema and size limits]
      S --> RL[Per-user burst limit]
      RL --> PG[Prompt guards<br/>default, regex, classifier]
      PG --> Q[Tenant token budget]
      Q --> C[Semantic cache<br/>per tenant]
      C --> M[Mask card numbers<br/>and Emirates IDs]
      M --> RT[AI router<br/>by plan, with failover]
      MCP[MCP servers<br/>one per tenant]
    end
    A -->|/v1/assist| V
    A -->|/v1/wallets/id/transactions| V
    G -->|/mcp/tenant| MCP
    V -.->|keys| IDP
    PG -.-> CL[Classifier service]
    C -.-> RD[(Redis)]
    Q -.-> RD
    RT -->|premium, gateway-held key| VD[LLM vendor stand-in<br/>qwen2.5 1.5B]
    RT -->|standard and failover| OL[Self-hosted model<br/>qwen2.5 0.5B]
    MCP --> WA[Wallet back office<br/>responses masked]
    GW -.->|OpenTelemetry| PR[Prometheus and Grafana]
```

Rejected calls cost nothing: the scenarios read the vendor's call counter to show that unauthenticated
and guard-blocked prompts never reach a model. More in [docs/architecture.md](docs/architecture.md).

## Run it

You need Docker (about 6 GB of memory for the Docker VM, 2 GB of disk) and a **KrakenD Enterprise
license**. KrakenD offers trial licenses. The license never enters this repository: see [SECURITY.md](SECURITY.md).

```bash
export KRAKEND_LICENSE_FILE=/path/outside/the/repo/LICENSE
make setup      # local models, embedding model, demo identity provider and tokens
make up         # gateway, identity provider, vendor stand-in, classifier, back office, Redis, Ollama
make test       # 33 scenarios, writes results/RESULTS.md
make observability && make traffic   # dashboard at http://localhost:3000
```

Try it by hand:

```bash
curl -s localhost:8080/v1/assist -H @tokens/maya.header -H 'Content-Type: application/json' \
  -d '{"contents":"My card 4111 1111 1111 1234 was declined online. Why?"}'
```

The model receives `My card [card ending 1234] was declined online. Why?`; the vendor stand-in's
`GET localhost:8101/__stats` shows what it saw.

Behind a TLS-inspecting corporate proxy, set `EXTRA_CA_FILE` to a PEM bundle with the proxy's root
certificate for the setup scripts.

Without a license you can still render and validate the whole configuration:

```bash
make render lint
```

## Latest run

![33 of 33 scenarios passing](docs/img/test-run.png)

The same run, with expected and actual result per scenario: [results/RESULTS.md](results/RESULTS.md).

## Personas

| Token | Tenant | Plan | Role |
|---|---|---|---|
| `maya` | falcon-retail | premium | support_agent |
| `omar` | falcon-retail | premium | support_supervisor |
| `lena` | falcon-merchants | standard | support_agent |
| `ravi` | falcon-merchants | standard | auditor |
| `expired`, `wrong-audience`, `forged` | | | negative cases |

## Repository layout

```
config/
  krakend.tmpl            the gateway, as one Flexible Configuration template
  settings/               service (identity, roles, tenants), providers, governance (limits, budgets)
  templates/              repeated blocks: JWT validator, per-tenant MCP server and entrypoints
  runtime/                request and response masking templates (evaluated per request)
services/                 stand-ins: LLM vendor, classifier, wallet back office (standard library Python)
tests/run.py              the 33 scenarios
scripts/                  setup, token minting, schema lint, repository guard, traffic generator
observability/            Prometheus scrape config, Grafana datasource and dashboard
docs/                     architecture, decision records, threat model
```

## Design decisions

* [0001 The gateway holds the only vendor key](docs/adr/0001-gateway-holds-the-vendor-key.md)
* [0002 Prompt guards fail closed](docs/adr/0002-prompt-guards-fail-closed.md)
* [0003 Mask personal data before the model, and again on the way out](docs/adr/0003-mask-before-the-model.md)
* [0004 One MCP server per tenant](docs/adr/0004-tenant-scoped-mcp-servers.md)
* [0005 Two cost controls and a cache that respects tenants](docs/adr/0005-cost-controls.md)
* [0006 One template, settings per concern, CI without a license](docs/adr/0006-flexible-config-and-license-free-ci.md)
* [Threat model](docs/threat-model.md)

## Limits

* The models are small local stand-ins (qwen2.5 0.5B and 1.5B on CPU). Answers are short and
  latency is CPU latency; the controls are what this repository demonstrates.
* Regex masking catches well-formed numbers only. Production adds a PII classifier and field allow-lists.
* MCP calls reach the back office without user identity in KrakenD 3.0 (see ADR 0004).
* The classifier is a rule-based stand-in for a trained model.

## License

Code and docs: [MIT](LICENSE.md). KrakenD Enterprise is a commercial product of KrakenD S.L. and needs
its own license.
