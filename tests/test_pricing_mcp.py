import asyncio
import json

import pytest

from aws_pricing_mcp import server
from aws_pricing_mcp.estimate import Estimate, LineItem, lambda_monthly_usd
from aws_pricing_mcp.pricing import PricingClient, parse_on_demand, term_match_filters


def price_item(sku="SKU1", usd="0.0816", unit="Hrs", **attrs):
    return json.dumps(
        {
            "product": {"sku": sku, "attributes": {"instanceType": "m7g.large", "vcpu": "2", "memory": "8 GiB", **attrs}},
            "terms": {
                "OnDemand": {
                    "T1": {
                        "priceDimensions": {
                            "D1": {
                                "description": "$0.0816 per On Demand Linux m7g.large Instance Hour",
                                "unit": unit,
                                "pricePerUnit": {"USD": usd},
                                "beginRange": "0",
                                "endRange": "Inf",
                            }
                        }
                    }
                }
            },
        }
    )


class FakePricing:
    def __init__(self, items):
        self.items, self.calls = items, []

    def get_products(self, **kwargs):
        self.calls.append(kwargs)
        return {"PriceList": self.items}

    def describe_services(self, **kwargs):
        if "ServiceCode" in kwargs:
            return {"Services": [{"ServiceCode": kwargs["ServiceCode"], "AttributeNames": ["b", "a"]}]}
        if kwargs.get("NextToken") is None:
            return {"Services": [{"ServiceCode": "AmazonEC2"}], "NextToken": "t"}
        return {"Services": [{"ServiceCode": "AWSLambda"}]}

    def get_attribute_values(self, **kwargs):
        return {"AttributeValues": [{"Value": "m7g.large"}, {"Value": "t3.micro"}]}


def test_term_match_filters_skips_empty():
    assert term_match_filters({"a": "1", "b": ""}) == [{"Type": "TERM_MATCH", "Field": "a", "Value": "1"}]


def test_parse_on_demand():
    [dim] = parse_on_demand(price_item(), keep_attributes=("vcpu",))
    assert dim.usd_per_unit == pytest.approx(0.0816)
    assert dim.attributes == {"vcpu": "2"}


def test_list_services_paginates():
    client = PricingClient(FakePricing([]))
    assert client.list_services() == ["AWSLambda", "AmazonEC2"]
    assert client.list_services("lambda") == ["AWSLambda"]


def test_ec2_picks_cheapest_nonzero_hourly():
    fake = FakePricing([price_item(usd="0.0"), price_item(sku="S2", usd="0.0816"), price_item(sku="S3", usd="0.5")])
    dim = PricingClient(fake).ec2_hourly_price("m7g.large", "us-east-1")
    assert dim.sku == "S2"
    fields = {f["Field"] for f in fake.calls[0]["Filters"]}
    assert {"instanceType", "regionCode", "capacitystatus", "preInstalledSw"} <= fields


def test_estimate_totals_and_markdown():
    est = Estimate("Demo")
    est.add(LineItem("EC2", "m7g.large x2", 0.0816, 1460, "Hrs", "us-east-1"))
    est.add(LineItem("S3", "Standard storage", 0.023, 100, "GB-Mo"))
    assert est.monthly_total == pytest.approx(121.44, abs=0.01)
    md = est.to_markdown()
    assert "Monthly total" in md and "m7g.large x2" in md
    assert est.to_csv().splitlines()[0].startswith("service,")


def test_estimate_rejects_negative():
    with pytest.raises(ValueError):
        Estimate().add(LineItem("x", "y", -1, 1, "u"))


def test_lambda_math():
    out = lambda_monthly_usd(1_000_000, 200, 1024, 0.0000133334, 0.20)
    assert out["gb_seconds"] == 200_000
    assert out["total_usd"] == pytest.approx(2.8667, abs=1e-3)


def call(name, args):
    result = asyncio.run(server.server.call_tool(name, args))
    return result.content[0].text


def test_server_tools_end_to_end():
    server.set_pricing_client(PricingClient(FakePricing([price_item()])))
    server.estimate.clear()
    tools = {t.name for t in asyncio.run(server.server.list_tools())}
    assert {"find_prices", "ec2_instance_price", "add_line_item", "get_estimate"} <= tools

    ec2 = json.loads(call("ec2_instance_price", {"instance_type": "m7g.large", "count": 2}))
    assert ec2["monthly_usd"] == pytest.approx(119.14, abs=0.01)

    call("add_line_item", {"service": "EC2", "description": "web", "usd_per_unit": 0.0816, "quantity": 730, "unit": "Hrs"})
    assert "Monthly total" in call("get_estimate", {"name": "Test"})
