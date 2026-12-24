# 0005. Two cost controls and a cache that respects tenants

Status: accepted

## Context
LLM cost grows with tokens, not requests. A single user in a loop and a whole tenant on a busy day are
different risks.

## Decision
* Per user: a Redis-backed burst limit (`qos/ratelimit/router/redis`, 20 requests a minute, keyed on the
  verified `sub` claim). It protects capacity.
* Per tenant: an hourly token budget (`governance/quota` weighted by the `usage` the model returns),
  4,000 tokens for premium and 600 for standard in this demo. It protects money.
* Semantic cache (`ai/semantic-cache`, MiniLM embeddings in Redis, cosine distance 0.15), keyed per
  tenant with `key_variants`, so one tenant's answers are never served to another.
* Routing by plan: premium tenants get the larger vendor model with failover to the self-hosted one;
  standard tenants stay on the self-hosted model and never reach the vendor.

## Consequences
* Repeated and rephrased questions cost nothing after the first answer (0.02 to 0.03 s in the run).
* A cache hit returns an answer written for an earlier prompt; for account-specific questions the
  cache must be scoped tighter (per user) or skipped. Here it serves general support questions.
* Budgets are enforced after the call that crosses them: the last call completes, the next one gets 429.
* Proven by the five cost scenarios and the routing scenarios.
