"""Thin, testable wrapper around the AWS Price List Query API (service code `pricing`).

The Price List API is only served from a few regions (us-east-1, eu-central-1, ap-south-1),
but it returns prices for every region, including GovCloud (us-gov-west-1, us-gov-east-1).
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import Any

PRICING_API_REGION = "us-east-1"
MAX_RESULTS_CAP = 100


@dataclass(frozen=True)
class PriceDimension:
    sku: str
    description: str
    unit: str
    usd_per_unit: float
    begin_range: str
    end_range: str
    attributes: dict[str, str]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def term_match_filters(filters: dict[str, str]) -> list[dict[str, str]]:
    """Convert {"regionCode": "us-east-1"} into the API's TERM_MATCH filter list."""
    return [{"Type": "TERM_MATCH", "Field": k, "Value": str(v)} for k, v in filters.items() if v not in (None, "")]


def parse_on_demand(price_item: str | dict, keep_attributes: tuple[str, ...] = ()) -> list[PriceDimension]:
    """Extract OnDemand price dimensions from one PriceList entry (a JSON string)."""
    item = json.loads(price_item) if isinstance(price_item, str) else price_item
    product = item.get("product", {})
    attrs = product.get("attributes", {})
    kept = {k: attrs[k] for k in keep_attributes if k in attrs} if keep_attributes else attrs
    dims: list[PriceDimension] = []
    for term in item.get("terms", {}).get("OnDemand", {}).values():
        for dim in term.get("priceDimensions", {}).values():
            usd = dim.get("pricePerUnit", {}).get("USD")
            if usd is None:
                continue
            dims.append(
                PriceDimension(
                    sku=product.get("sku", ""),
                    description=dim.get("description", ""),
                    unit=dim.get("unit", ""),
                    usd_per_unit=float(usd),
                    begin_range=str(dim.get("beginRange", "0")),
                    end_range=str(dim.get("endRange", "Inf")),
                    attributes=kept,
                )
            )
    return dims


class PricingClient:
    """Wraps boto3's pricing client. Pass a fake client in tests."""

    def __init__(self, client=None, region: str = PRICING_API_REGION):
        if client is None:
            import boto3

            client = boto3.client("pricing", region_name=region)
        self._client = client

    def list_services(self, contains: str = "") -> list[str]:
        codes: list[str] = []
        token = None
        while True:
            kwargs = {"MaxResults": 100, **({"NextToken": token} if token else {})}
            resp = self._client.describe_services(**kwargs)
            codes += [s["ServiceCode"] for s in resp.get("Services", [])]
            token = resp.get("NextToken")
            if not token:
                break
        needle = contains.lower()
        return sorted(c for c in codes if needle in c.lower())

    def service_attributes(self, service_code: str) -> list[str]:
        resp = self._client.describe_services(ServiceCode=service_code, MaxResults=1)
        services = resp.get("Services", [])
        return sorted(services[0].get("AttributeNames", [])) if services else []

    def attribute_values(self, service_code: str, attribute: str, contains: str = "", limit: int = 50) -> list[str]:
        values: list[str] = []
        token = None
        while len(values) < 2000:
            kwargs = {"ServiceCode": service_code, "AttributeName": attribute, "MaxResults": 100}
            if token:
                kwargs["NextToken"] = token
            resp = self._client.get_attribute_values(**kwargs)
            values += [v["Value"] for v in resp.get("AttributeValues", [])]
            token = resp.get("NextToken")
            if not token:
                break
        needle = contains.lower()
        return sorted(v for v in values if needle in v.lower())[:limit]

    def find_prices(
        self,
        service_code: str,
        filters: dict[str, str],
        max_results: int = 20,
        keep_attributes: tuple[str, ...] = (),
    ) -> list[PriceDimension]:
        max_results = max(1, min(max_results, MAX_RESULTS_CAP))
        out: list[PriceDimension] = []
        token = None
        while len(out) < max_results:
            kwargs = {
                "ServiceCode": service_code,
                "Filters": term_match_filters(filters),
                "FormatVersion": "aws_v1",
                "MaxResults": min(100, max_results),
            }
            if token:
                kwargs["NextToken"] = token
            resp = self._client.get_products(**kwargs)
            for item in resp.get("PriceList", []):
                out += parse_on_demand(item, keep_attributes)
            token = resp.get("NextToken")
            if not token:
                break
        return out[:max_results]

    def ec2_hourly_price(
        self,
        instance_type: str,
        region: str,
        operating_system: str = "Linux",
        tenancy: str = "Shared",
    ) -> PriceDimension | None:
        """On-demand hourly price for one EC2 instance (no pre-installed software, used capacity)."""
        dims = self.find_prices(
            "AmazonEC2",
            {
                "instanceType": instance_type,
                "regionCode": region,
                "operatingSystem": operating_system,
                "tenancy": tenancy,
                "preInstalledSw": "NA",
                "capacitystatus": "Used",
                "licenseModel": "No License required" if operating_system == "Linux" else "",
            },
            max_results=10,
            keep_attributes=("instanceType", "vcpu", "memory", "regionCode", "operatingSystem"),
        )
        hourly = [d for d in dims if d.unit.lower().startswith("hr") and d.usd_per_unit > 0]
        return min(hourly, key=lambda d: d.usd_per_unit) if hourly else None
