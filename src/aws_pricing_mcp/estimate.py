"""A small, deterministic estimate builder: line items in, Markdown/CSV out."""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field

HOURS_PER_MONTH = 730  # AWS Pricing Calculator convention


@dataclass
class LineItem:
    service: str
    description: str
    usd_per_unit: float
    quantity: float
    unit: str
    region: str = ""

    @property
    def monthly_usd(self) -> float:
        return round(self.usd_per_unit * self.quantity, 4)


@dataclass
class Estimate:
    name: str = "AWS cost estimate"
    items: list[LineItem] = field(default_factory=list)

    def add(self, item: LineItem) -> LineItem:
        if item.quantity < 0 or item.usd_per_unit < 0:
            raise ValueError("quantity and usd_per_unit must be non-negative")
        self.items.append(item)
        return item

    def remove(self, index: int) -> LineItem:
        return self.items.pop(index)

    def clear(self) -> None:
        self.items.clear()

    @property
    def monthly_total(self) -> float:
        return round(sum(i.monthly_usd for i in self.items), 2)

    @property
    def annual_total(self) -> float:
        return round(self.monthly_total * 12, 2)

    def to_markdown(self) -> str:
        lines = [
            f"## {self.name}",
            "",
            "| # | Service | Description | Region | Unit price (USD) | Quantity | Unit | Monthly (USD) |",
            "|---|---|---|---|---:|---:|---|---:|",
        ]
        for n, i in enumerate(self.items):
            lines.append(
                f"| {n} | {i.service} | {i.description} | {i.region or '-'} | {i.usd_per_unit:.6g} | "
                f"{i.quantity:,.4g} | {i.unit} | {i.monthly_usd:,.2f} |"
            )
        lines += [
            "",
            f"**Monthly total:** ${self.monthly_total:,.2f} · **Annual:** ${self.annual_total:,.2f}",
            "",
            "_On-demand list prices from the AWS Price List API. Excludes taxes, support, "
            "free tier, savings plans and data-transfer unless listed._",
        ]
        return "\n".join(lines)

    def to_csv(self) -> str:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["service", "description", "region", "usd_per_unit", "quantity", "unit", "monthly_usd"])
        for i in self.items:
            writer.writerow([i.service, i.description, i.region, i.usd_per_unit, i.quantity, i.unit, i.monthly_usd])
        return buf.getvalue()


def lambda_monthly_usd(
    requests_per_month: float,
    avg_duration_ms: float,
    memory_mb: int,
    usd_per_gb_second: float,
    usd_per_million_requests: float,
) -> dict[str, float]:
    """Lambda cost math (before free tier). Prices are passed in so they come from the API."""
    gb_seconds = requests_per_month * (avg_duration_ms / 1000) * (memory_mb / 1024)
    compute = gb_seconds * usd_per_gb_second
    requests = requests_per_month / 1_000_000 * usd_per_million_requests
    return {
        "gb_seconds": round(gb_seconds, 2),
        "compute_usd": round(compute, 4),
        "requests_usd": round(requests, 4),
        "total_usd": round(compute + requests, 4),
    }
