"""MCP server exposing AWS Price List lookups and a running cost estimate.

Run:  aws-pricing-mcp            (stdio, for Claude Desktop / Claude Code)
      aws-pricing-mcp --http     (streamable HTTP on :8000/mcp)
"""
from __future__ import annotations

import argparse
import os

from mcp.server.mcpserver import MCPServer

from .estimate import HOURS_PER_MONTH, Estimate, LineItem
from .pricing import PricingClient

INSTRUCTIONS = """\
Look up AWS on-demand list prices and build cost estimates.
Workflow: list_services -> service_attributes -> attribute_values -> find_prices,
or use ec2_instance_price for EC2. Add priced items with add_line_item and finish with get_estimate.
Always state that figures are on-demand list prices and may exclude discounts, tax and free tier.
"""

server = MCPServer(name="aws-pricing", instructions=INSTRUCTIONS, version="0.1.0")
_pricing: PricingClient | None = None
estimate = Estimate()


def pricing() -> PricingClient:
    global _pricing
    if _pricing is None:
        _pricing = PricingClient()
    return _pricing


def set_pricing_client(client: PricingClient) -> None:
    """Inject a client (used by tests)."""
    global _pricing
    _pricing = client


@server.tool()
def list_services(contains: str = "") -> dict:
    """List AWS Price List service codes (e.g. AmazonEC2, AWSLambda). Optionally filter by substring."""
    codes = pricing().list_services(contains)
    return {"count": len(codes), "service_codes": codes}


@server.tool()
def service_attributes(service_code: str) -> dict:
    """List the attribute names you can filter on for a service code."""
    return {"service_code": service_code, "attributes": pricing().service_attributes(service_code)}


@server.tool()
def attribute_values(service_code: str, attribute: str, contains: str = "", limit: int = 50) -> dict:
    """List valid values for one attribute (e.g. AmazonEC2 / instanceType, contains='m7g')."""
    values = pricing().attribute_values(service_code, attribute, contains, limit)
    return {"service_code": service_code, "attribute": attribute, "values": values}


@server.tool()
def find_prices(service_code: str, filters: dict[str, str], max_results: int = 20) -> dict:
    """Find on-demand price dimensions. `filters` are exact-match attributes, e.g.
    {"regionCode": "us-east-1", "instanceType": "m7g.large", "operatingSystem": "Linux"}."""
    dims = pricing().find_prices(service_code, filters, max_results)
    return {"count": len(dims), "prices": [d.to_dict() for d in dims]}


@server.tool()
def ec2_instance_price(
    instance_type: str,
    region: str = "us-east-1",
    operating_system: str = "Linux",
    hours_per_month: float = HOURS_PER_MONTH,
    count: int = 1,
) -> dict:
    """On-demand price for an EC2 instance type in a region, with a monthly figure for `count` instances."""
    dim = pricing().ec2_hourly_price(instance_type, region, operating_system)
    if dim is None:
        return {"found": False, "message": f"No on-demand {operating_system} price for {instance_type} in {region}"}
    return {
        "found": True,
        "instance_type": instance_type,
        "region": region,
        "usd_per_hour": dim.usd_per_unit,
        "monthly_usd": round(dim.usd_per_unit * hours_per_month * count, 2),
        "vcpu": dim.attributes.get("vcpu"),
        "memory": dim.attributes.get("memory"),
        "description": dim.description,
    }


@server.tool()
def add_line_item(
    service: str,
    description: str,
    usd_per_unit: float,
    quantity: float,
    unit: str,
    region: str = "",
) -> dict:
    """Add a priced line to the running estimate. Monthly cost = usd_per_unit * quantity."""
    item = estimate.add(LineItem(service, description, usd_per_unit, quantity, unit, region))
    return {"index": len(estimate.items) - 1, "monthly_usd": item.monthly_usd, "monthly_total": estimate.monthly_total}


@server.tool()
def remove_line_item(index: int) -> dict:
    """Remove a line from the estimate by its index."""
    removed = estimate.remove(index)
    return {"removed": removed.description, "monthly_total": estimate.monthly_total}


@server.tool()
def get_estimate(name: str = "", fmt: str = "markdown") -> str:
    """Return the estimate as 'markdown' (default) or 'csv'."""
    if name:
        estimate.name = name
    return estimate.to_csv() if fmt == "csv" else estimate.to_markdown()


@server.tool()
def clear_estimate() -> str:
    """Start a new, empty estimate."""
    estimate.clear()
    return "Estimate cleared."


@server.resource("pricing://guide")
def guide() -> str:
    """Common service codes and filter attributes."""
    return (
        "EC2: AmazonEC2 (instanceType, regionCode, operatingSystem, tenancy, preInstalledSw, capacitystatus)\n"
        "Lambda: AWSLambda (regionCode, group e.g. AWS-Lambda-Duration-ARM, AWS-Lambda-Requests)\n"
        "S3: AmazonS3 (regionCode, storageClass, volumeType)\n"
        "RDS: AmazonRDS (instanceType, regionCode, databaseEngine, deploymentOption)\n"
        "Bedrock: AmazonBedrock (regionCode, model)\n"
        "GovCloud regions: us-gov-west-1, us-gov-east-1\n"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="AWS Pricing MCP server")
    parser.add_argument("--http", action="store_true", help="serve streamable HTTP instead of stdio")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    args = parser.parse_args()
    if args.http:
        server.run("streamable-http", host="127.0.0.1", port=args.port)
    else:
        server.run("stdio")


if __name__ == "__main__":
    main()
