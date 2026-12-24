# Falcon Wallet AI gateway: common tasks. KRAKEND_LICENSE_FILE must point at your own license.
SHELL := /bin/bash
COMPOSE := docker compose

.PHONY: hooks setup up down reset test render lint guard logs observability traffic

setup:            ## models, embedding model, demo identity provider
	scripts/setup.sh

up:               ## start the stack
	$(COMPOSE) up -d --wait

observability:    ## start Prometheus and Grafana too (http://localhost:3000)
	$(COMPOSE) --profile observability up -d --wait

down:             ## stop everything and free the memory
	$(COMPOSE) --profile observability down

reset:            ## clean state between test runs (counters, quotas, cache, wallets)
	$(COMPOSE) exec -T redis redis-cli FLUSHALL >/dev/null
	$(COMPOSE) restart gateway wallet-api vendor classifier >/dev/null
	$(COMPOSE) up -d --wait >/dev/null

test: reset       ## run every scenario and write results/RESULTS.md
	python3 tests/run.py

render:           ## render the flexible config to .rendered/ and check its syntax (no license needed)
	mkdir -p .rendered
	docker run --rm --user "$$(id -u):$$(id -g)" -v "$$PWD:/etc/krakend" -v "$$PWD/.rendered:/tmp" -w /etc/krakend \
	  -e PREMIUM_VENDOR_KEY=sk-render-only krakend/krakend-ee:3.0 check -tc /etc/krakend/config/krakend.tmpl

lint: render      ## validate the rendered config against the public KrakenD 3.0 schema
	scripts/lint.sh .rendered/krakend.rendered.json

hooks:            ## install the repository guard as a git pre-commit hook
	printf '#!/bin/sh\nexec scripts/guard.sh\n' > .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit

guard:            ## fail if anything that looks like a license or private key is tracked by git
	scripts/guard.sh

traffic:          ## four minutes of mixed traffic for the dashboard
	python3 scripts/traffic.py --minutes 4

logs:
	$(COMPOSE) logs -f gateway
