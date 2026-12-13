# AWS Pricing MCP Server

![CI](https://github.com/abraham-musa/aws-pricing-mcp-server/actions/workflows/ci.yml/badge.svg)
![MCP](https://img.shields.io/badge/MCP-2.x-6b46c1)
![License](https://img.shields.io/badge/license-MIT-blue)

A [Model Context Protocol](https://modelcontextprotocol.io) server that gives Claude (or any MCP client) **live AWS list prices** and a **running cost estimate** it can build line by line. You can ask *"what would 3 m7g.large in us-gov-west-1 plus 2 TB of S3 cost per month?"* and get a sourced table back, without opening the Pricing Calculator.

```mermaid
sequenceDiagram
    participant U as You
    participant C as Claude
    participant M as aws-pricing MCP
    participant P as AWS Price List API
    U->>C: "Estimate 3x m7g.large + 2 TB S3 in us-east-1"
    C->>M: ec2_instance_price(m7g.large, us-east-1, count=3)
    M->>P: GetProducts (TERM_MATCH filters)
    P-->>M: PriceList JSON
    M-->>C: $/hr, monthly
    C->>M: find_prices(AmazonS3, {...})
    C->>M: add_line_item(...) ×2
    C->>M: get_estimate()
    M-->>C: Markdown table + totals
    C-->>U: Estimate with assumptions
```

## Tools

| Tool | Purpose |
|---|---|
| `list_services(contains)` | Find service codes (`AmazonEC2`, `AWSLambda`, `AmazonBedrock`, …) |
| `service_attributes(service_code)` | Which attributes you can filter on |
| `attribute_values(service_code, attribute, contains)` | Valid values, e.g. every `m7g` instance type |
| `find_prices(service_code, filters, max_results)` | On-demand price dimensions for exact-match filters |
| `ec2_instance_price(instance_type, region, operating_system, count)` | One-call EC2 hourly + monthly price |
| `add_line_item` / `remove_line_item` / `clear_estimate` | Build an estimate |
| `get_estimate(name, fmt)` | Markdown table or CSV with monthly and annual totals |

There is also a resource, `pricing://guide`, listing common service codes and filter attributes.

## Install

```bash
pipx install git+https://github.com/abraham-musa/aws-pricing-mcp-server
# or, from a clone:
pip install -e ".[dev]"
```

AWS credentials need `pricing:DescribeServices`, `pricing:GetAttributeValues` and `pricing:GetProducts`; see [`docs/iam-policy.json`](docs/iam-policy.json). The Price List API is read-only and free to call.

### Claude Desktop / Claude Code

```json
{
  "mcpServers": {
    "aws-pricing": {
      "command": "aws-pricing-mcp",
      "env": { "AWS_PROFILE": "default" }
    }
  }
}
```

Claude Code: `claude mcp add aws-pricing -- aws-pricing-mcp`

### HTTP mode

```bash
aws-pricing-mcp --http --port 8000   # http://127.0.0.1:8000/mcp
```

## Example prompts

- "What does an m7g.xlarge cost per month in us-east-1 vs us-gov-west-1?"
- "Build an estimate for 2× r7g.large RDS PostgreSQL Multi-AZ, 500 GB gp3, in us-east-1."
- "Price 1M Lambda invocations at 300 ms and 1 GB on arm64."

## Design notes

- **Thin and testable.** `PricingClient` takes an injected boto3 client, so the tests never call AWS.
- **Deterministic math.** Prices come from the API, and arithmetic happens in Python (`estimate.py`), never in the model.
- **730 hours a month**, matching the AWS Pricing Calculator convention.
- **GovCloud is included.** The Price List API lives in `us-east-1` but returns `us-gov-*` prices.

More detail: [docs/architecture.md](docs/architecture.md) · [Wiki](../../wiki)

## Limitations

On-demand list prices only: no Savings Plans, RIs, EDP discounts, free tier or tax. Data transfer is only included if you add it as a line item. Always validate a final quote in the [AWS Pricing Calculator](https://calculator.aws).

## License

MIT
