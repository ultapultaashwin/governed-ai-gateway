# 0004. One MCP server per tenant

Status: accepted

## Context
Agents use MCP tools to read balances, list transactions and freeze wallets. The REST endpoint enforces
tenancy by passing the verified `tenant` claim to the back office as `X-Tenant`.
While building this, I found that in KrakenD 3.0 an MCP tool workflow only receives the tool arguments:
the caller's headers and JWT claims do not reach the workflow backend (a `{JWT.tenant}` placeholder in a
workflow URL stays unresolved). A single shared tool server would therefore lose the tenant boundary.

## Decision
Generate one MCP server per tenant from a single template (`config/templates/mcp_server.tmpl`), with
the tenant fixed in every backend path, and expose it at `/mcp/<tenant>`. Each entrypoint:
* requires a JWT issued for the MCP audience (an API token cannot open it),
* rejects tokens of another tenant with a JWT security policy (`JWT.tenant == '<tenant>'`),
* filters tools by role (`tool_audience_source` on the propagated roles claim): agents see read tools,
  only supervisors see and can call `freeze-wallet`.

## Consequences
* Adding a tenant is one line in `config/settings/service.json`.
* The back office cannot attribute an MCP call to a user, only to a tenant. Per-user attribution for
  MCP lives in the gateway access log. If KrakenD adds header propagation to MCP workflows, the per-user
  audit can move to the back office and the servers can collapse into one.
* Proven by the six MCP scenarios.
