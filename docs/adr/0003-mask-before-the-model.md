# 0003. Mask personal data before the model, and again on the way out

Status: accepted

## Context
Customers paste card numbers and Emirates ID numbers into support chats. Back-office APIs return full
card numbers because other systems need them.

## Decision
* Request side: `modifier/request-body-generator` rewrites the prompt before it leaves the gateway.
  Card numbers keep the last four digits (`[card ending 1234]`), Emirates IDs are replaced entirely.
  The model can still help ("the card ending 1234 was declined") without ever holding the number.
* Response side: `modifier/response-body-generator` masks any card number anywhere in a back-office
  response, so a new field added by the API team cannot leak by accident. The same template protects
  the REST endpoint and the MCP tools.

## Consequences
* The vendor never stores what it never received; data residency questions shrink to "masked text".
* Regex masking is a floor, not a ceiling: it catches well-formed numbers. A production system adds a
  PII classifier and allow-lists of fields.
* Proven by "Prompt with a card number and an Emirates ID" (vendor saw 0 of each), "Back-office
  response with full card numbers" and "Supervisor reads masked transactions".
