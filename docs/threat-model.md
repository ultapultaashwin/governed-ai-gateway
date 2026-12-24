# Threat model (short)

Scope: the support assistant (`/v1/assist`), the back-office read (`/v1/wallets/{id}/transactions`) and
the agent tools (`/mcp/<tenant>`). Actors: customers (indirectly, through what they type), support
agents, supervisors, auditors, AI agents using MCP, and anyone who reaches the gateway.

| # | Threat | Control | Scenario |
|---|--------|---------|----------|
| 1 | Anonymous or replayed calls spend tokens | JWT validation (signature, expiry, issuer, audience); 401 before any model call | No token, Expired, Unknown key, Wrong audience |
| 2 | A valid user outside support uses the assistant | Role check on the endpoint | Auditor asks the assistant (403) |
| 3 | An API token is reused to drive agent tools | Separate MCP audience | API token used on the MCP server |
| 4 | Client picks an expensive model or sends huge prompts | JSON schema with `additionalProperties: false`, length caps, 4 KB payload cap | Unknown field, Body without contents, Oversized payload |
| 5 | Prompt injection and jailbreaks | KrakenD default guards | Jailbreak |
| 6 | Staff talked into overriding limits | Custom regex guard | Refund limit override |
| 7 | Social engineering for another customer's data | Classifier guard | Another customer's transactions |
| 8 | Guard dependency down, protection silently off | Fail closed | Classifier down |
| 9 | Card numbers and national IDs sent to a third-party model | Request masking | Card number and Emirates ID |
| 10 | Vendor key leaks through a client, or user tokens leak to the vendor | Gateway-held key, no header forwarding | Vendor credentials isolated |
| 11 | Back office leaks full card numbers | Response masking (REST and MCP) | Back-office response, Masked transactions |
| 12 | Cross-tenant data access | Verified tenant claim to the back office; tenant-scoped MCP servers with JWT policy | Another tenant's wallet (REST and MCP) |
| 13 | Agent performs a privileged action | Tool audiences by role | Agent tries to freeze a wallet |
| 14 | Vendor outage takes support down | Router failover to the self-hosted model | Premium vendor outage |
| 15 | Runaway user or tenant cost | Burst limit per user, token budget per tenant | Burst limit, Token budget |
| 16 | Cache serves one tenant's answers to another | Cache keyed per tenant | Same question from another tenant |
| 17 | Client forges identity headers (X-Tenant, X-Plan) | Claims propagated from the verified token overwrite client values | Client forges X-Tenant, Client forges X-Plan |

Out of scope here: TLS termination, WAF, bot management, model output moderation, long-term audit
storage. Each would sit in front of or next to this gateway in production.
