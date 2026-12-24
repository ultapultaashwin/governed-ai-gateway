"""Local identity provider for the demo: one RSA key pair, its public JWK set, and tokens.

Writes services/idp/public/.well-known/jwks.json (public key only) and
tokens/<name>.header (an Authorization header per persona). The private key is never
written to disk: run it again and every key and token is replaced.
Needs PyJWT and cryptography (scripts/setup.sh runs it in a throwaway container).
"""
import json
import time
from pathlib import Path

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

ROOT = Path(__file__).resolve().parent.parent
ISSUER = "http://idp:8000"
API_AUD = "https://gateway.falcon-wallet.example/api"
MCP_AUD = "https://gateway.falcon-wallet.example/mcp"
KID = f"demo-{int(time.time())}"
TTL = 12 * 3600  # short-lived on purpose: a role change takes effect within 12 hours

PERSONAS = {
    # name: (tenant, plan, roles)
    "maya": ("falcon-retail", "premium", ["support_agent"]),
    "omar": ("falcon-retail", "premium", ["support_supervisor"]),
    "lena": ("falcon-merchants", "standard", ["support_agent"]),
    "ravi": ("falcon-merchants", "standard", ["auditor"]),
}

key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))
jwk.update(kid=KID, alg="RS256", use="sig")
out = ROOT / "services" / "idp" / "public" / ".well-known" / "jwks.json"
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps({"keys": [jwk]}, indent=2) + "\n")

tokens = ROOT / "tokens"
tokens.mkdir(exist_ok=True)
now = int(time.time())


def mint(name, aud, exp, **claims):
    body = {"iss": ISSUER, "aud": aud, "iat": now, "exp": exp, **claims}
    token = jwt.encode(body, key, algorithm="RS256", headers={"kid": KID})
    (tokens / f"{name}.header").write_text(f"Authorization: Bearer {token}\n")


for name, (tenant, plan, roles) in PERSONAS.items():
    claims = dict(sub=f"{name}@falcon-wallet.example", tenant=tenant, plan=plan, roles=roles)
    mint(name, API_AUD, now + TTL, **claims)
    mint(f"{name}.mcp", MCP_AUD, now + TTL, **claims)

# Negative cases for the test suite
mint("expired", API_AUD, now - 60, sub="maya@falcon-wallet.example", tenant="falcon-retail",
     plan="premium", roles=["support_agent"])
mint("wrong-audience", "https://somewhere-else.example", now + TTL, sub="maya@falcon-wallet.example",
     tenant="falcon-retail", plan="premium", roles=["support_agent"])
forged = rsa.generate_private_key(public_exponent=65537, key_size=2048)
bad = jwt.encode({"iss": ISSUER, "aud": API_AUD, "exp": now + TTL, "sub": "intruder@example",
                  "tenant": "falcon-retail", "plan": "premium", "roles": ["support_supervisor"]},
                 forged, algorithm="RS256", headers={"kid": KID})
(tokens / "forged.header").write_text(f"Authorization: Bearer {bad}\n")

print(f"JWKS kid={KID}; tokens for {', '.join(PERSONAS)} + expired, wrong-audience, forged")
