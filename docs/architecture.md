# Architecture

```
src/aws_pricing_mcp/
├── pricing.py    PricingClient: pagination, TERM_MATCH filters, OnDemand parsing, EC2 helper
├── estimate.py   Estimate + LineItem: totals, Markdown and CSV rendering, Lambda math
└── server.py     MCPServer tool and resource definitions, CLI entry point
```

## Why an MCP server and not a prompt?

Models are unreliable at remembering prices, and prices change. The server gives the model **tools** that fetch authoritative numbers, and it keeps **arithmetic in code**. The model's job is choosing the right SKUs and explaining assumptions.

## Price List API notes

- Endpoint regions: `us-east-1`, `eu-central-1`, `ap-south-1`. The data covers all regions.
- `GetProducts` returns each product as a **JSON string** inside `PriceList`, which `parse_on_demand` decodes.
- Filters are `TERM_MATCH` (exact). Use `attribute_values` to discover exact strings first.
- EC2 queries need `preInstalledSw=NA` and `capacitystatus=Used`, or you'll get reservation-capacity and SQL-bundled SKUs.

## State

The estimate lives in process memory. Each stdio session (one Claude Desktop conversation) gets its own process, so its own estimate. In HTTP mode all clients share one estimate; per-session estimates are on the roadmap.

## Security

- Read-only IAM (`docs/iam-policy.json`).
- No credentials are stored. Standard boto3 credential chain (`AWS_PROFILE`, SSO, instance role).
- HTTP mode binds to `127.0.0.1` by default.
