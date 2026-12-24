# 0006. One template, settings per concern, CI without a license

Status: accepted

## Context
Gateway configs grow by copy and paste: the same validator block on every endpoint, the same tool on
every tenant. The license is needed to run KrakenD Enterprise, but not to check a config.

## Decision
* KrakenD Flexible Configuration: `config/krakend.tmpl` plus settings files per concern
  (`service`, `providers`, `governance`) and templates for repeated blocks (JWT validator, MCP server,
  MCP entrypoints).
* `make render` renders and syntax-checks the config with the Enterprise image and no license;
  `make lint` validates the rendered file against KrakenD's public 3.0 schema. CI runs both.

## Consequences
* Changing a limit, a model or an audience is a one-line settings change, reviewed in a pull request.
* CI proves the config is valid on every commit; only the end-to-end scenarios need a license, and they
  run locally (`make test`), with their latest output committed in `results/RESULTS.md`.
