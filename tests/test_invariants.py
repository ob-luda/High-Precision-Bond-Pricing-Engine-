from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from src.models import BondSpec
from src.pricing import implied_yield_from_clean_price, price_from_yield


def _make_bond(day_count: str = "ACT/365", freq: int = 2) -> BondSpec:
    return BondSpec(
        bond_id="TEST-BOND-01",
        face_value=Decimal("1000"),
        coupon_rate=Decimal("0.08"),
        frequency=freq,
        issue_date=date(2024, 1, 1),
        maturity_date=date(2029, 1, 1),
        settlement_date=date(2026, 6, 15),
        day_count=day_count,  # type: ignore[arg-type]
        demand_elasticity=Decimal("-0.90"),
    )


@pytest.mark.parametrize("day_count", ["ACT/365", "30/360", "ACT/ACT"])
def test_price_yield_strict_monotonicity(day_count: str) -> None:
    bond = _make_bond(day_count=day_count)
    yields = [Decimal("0.02"), Decimal("0.05"), Decimal("0.08"), Decimal("0.11"), Decimal("0.15")]
    prices = [price_from_yield(bond, y).clean_price for y in yields]
    for i in range(len(prices) - 1):
        assert prices[i] > prices[i + 1]


@pytest.mark.parametrize("day_count", ["ACT/365", "30/360", "ACT/ACT"])
@pytest.mark.parametrize("freq", [1, 2, 4, 12])
def test_dirty_equals_clean_plus_accrued(day_count: str, freq: int) -> None:
    bond = _make_bond(day_count=day_count, freq=freq)
    res = price_from_yield(bond, Decimal("0.0653"))
    assert res.dirty_price == res.clean_price + res.accrued_interest


def test_par_bond_on_coupon_date_prices_at_par() -> None:
    bond = BondSpec(
        bond_id="PAR-CHECK",
        face_value=Decimal("1000"),
        coupon_rate=Decimal("0.06"),
        frequency=2,
        issue_date=date(2025, 1, 1),
        maturity_date=date(2030, 1, 1),
        settlement_date=date(2026, 1, 1),
        day_count="30/360",
    )
    res = price_from_yield(bond, Decimal("0.06"))
    assert res.accrued_interest == Decimal("0.000000")
    assert abs(res.clean_price - Decimal("1000")) < Decimal("0.01")


def test_ytm_roundtrip_inversion() -> None:
    bond = _make_bond(day_count="ACT/ACT")
    ytm = Decimal("0.0742")
    val = price_from_yield(bond, ytm)
    recovered_ytm = implied_yield_from_clean_price(bond, val.clean_price)
    assert abs(recovered_ytm - ytm) < Decimal("1e-5")


def test_positive_convexity_and_negative_modified_duration_effect() -> None:
    bond = _make_bond()
    res = price_from_yield(bond, Decimal("0.07"))
    assert res.macaulay_duration > Decimal("0")
    assert res.modified_duration > Decimal("0")
    assert res.convexity > Decimal("0")
    assert res.elasticity_price_impact_pct < Decimal("0")
    assert res.estimated_demand_change_pct > Decimal("0")


def test_month_end_leap_year_schedule() -> None:
    bond = BondSpec(
        bond_id="MONTH-END",
        face_value=Decimal("1000"),
        coupon_rate=Decimal("0.05"),
        frequency=2,
        issue_date=date(2023, 8, 31),
        maturity_date=date(2028, 2, 29),
        settlement_date=date(2026, 3, 1),
        day_count="ACT/ACT",
    )
    res = price_from_yield(bond, Decimal("0.055"))
    assert res.clean_price > Decimal("0")


@pytest.mark.parametrize(
    "kwargs",
    [
        {"face_value": Decimal("0")},
        {"coupon_rate": Decimal("-0.01")},
        {"frequency": 3},
        {"issue_date": date(2026, 1, 1), "maturity_date": date(2025, 1, 1)},
        {"settlement_date": date(2023, 1, 1)},
        {"settlement_date": date(2029, 1, 1)},
    ],
)
def test_adversarial_inputs_rejected(kwargs: dict) -> None:
    base = dict(
        bond_id="ADV",
        face_value=Decimal("1000"),
        coupon_rate=Decimal("0.05"),
        frequency=2,
        issue_date=date(2024, 1, 1),
        maturity_date=date(2029, 1, 1),
        settlement_date=date(2026, 6, 15),
    )
    base.update(kwargs)
    with pytest.raises(ValueError):
        BondSpec(**base)