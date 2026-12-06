from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

from src.benchmarks import run_benchmark
from src.models import BondSpec
from src.pricing import default_sample_bonds, implied_yield_from_clean_price, price_from_yield


def _load_bonds_from_json(path: Path) -> list[tuple[BondSpec, Decimal]]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    items = raw if isinstance(raw, list) else raw.get("bonds", [])
    loaded: list[tuple[BondSpec, Decimal]] = []
    for item in items:
        spec = BondSpec(
            bond_id=str(item["bond_id"]),
            face_value=Decimal(str(item["face_value"])),
            coupon_rate=Decimal(str(item["coupon_rate"])),
            frequency=int(item["frequency"]),
            issue_date=date.fromisoformat(item["issue_date"]),
            maturity_date=date.fromisoformat(item["maturity_date"]),
            settlement_date=date.fromisoformat(item["settlement_date"]),
            day_count=item.get("day_count", "ACT/365"),
            demand_elasticity=Decimal(str(item.get("demand_elasticity", "-0.85"))),
        )
        loaded.append((spec, Decimal(str(item["ytm"]))))
    return loaded


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Yubi High-Precision Bond Pricing Engine")
    parser.add_argument("--input", type=Path, default=None, help="Optional JSON portfolio file")
    parser.add_argument("--bench-iters", type=int, default=500, help="Benchmark valuation count")
    args = parser.parse_args(argv)

    portfolio = _load_bonds_from_json(args.input) if args.input else default_sample_bonds()

    results = []
    for spec, ytm in portfolio:
        val = price_from_yield(spec, ytm)
        roundtrip_ytm = implied_yield_from_clean_price(spec, val.clean_price)
        results.append(
            {
                "bond_id": val.bond_id,
                "day_count": spec.day_count,
                "clean_price": str(val.clean_price),
                "dirty_price": str(val.dirty_price),
                "accrued_interest": str(val.accrued_interest),
                "yield_to_maturity": str(val.yield_to_maturity),
                "roundtrip_ytm_error": f"{abs(roundtrip_ytm - ytm):.2e}",
                "macaulay_duration": str(val.macaulay_duration),
                "modified_duration": str(val.modified_duration),
                "convexity": str(val.convexity),
                "elasticity_price_impact_pct_25bps": str(val.elasticity_price_impact_pct),
                "estimated_demand_change_pct_25bps": str(val.estimated_demand_change_pct),
            }
        )

    bench = run_benchmark(args.bench_iters)
    print(json.dumps({"valuations": results, "benchmark": bench}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())