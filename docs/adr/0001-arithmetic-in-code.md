# ADR-0001: Do cost arithmetic in the server, not in the model

- **Status:** Accepted
- **Date:** 2026-12-12

## Context

An early version returned raw prices and let the model multiply and sum. Totals were usually right, but sometimes off by rounding or by a dropped line, and nothing could verify them.

## Decision

The server owns an `Estimate` object. The model adds line items (unit price × quantity), and the server computes line totals, monthly and annual sums, and renders the table.

## Consequences

- Totals are reproducible and unit-tested.
- The model still chooses SKUs and quantities, so its assumptions show up in the line items, where a human can review them.
- The estimate is stateful, which matters for HTTP multi-client mode (see architecture notes).
