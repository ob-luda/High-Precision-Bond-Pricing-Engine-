from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Literal

DayCountConvention = Literal["30/360", "ACT/365", "ACT/ACT"]


@dataclass(frozen=True)
class BondSpec:
    bond_id: str
    face_value: Decimal
    coupon_rate: Decimal
    frequency: int
    issue_date: date
    maturity_date: date
    settlement_date: date
    day_count: DayCountConvention = "ACT/365"
    demand_elasticity: Decimal = Decimal("-0.85")

    def __post_init__(self) -> None:
        if self.face_value <= Decimal("0"):
            raise ValueError("face_value must be positive")
        if self.coupon_rate < Decimal("0"):
            raise ValueError("coupon_rate cannot be negative")
        if self.frequency not in (1, 2, 4, 12):
            raise ValueError("frequency must be one of 1, 2, 4, 12")
        if self.maturity_date <= self.issue_date:
            raise ValueError("maturity_date must be after issue_date")
        if not (self.issue_date <= self.settlement_date < self.maturity_date):
            raise ValueError("settlement_date must satisfy issue_date <= settlement_date < maturity_date")


@dataclass(frozen=True)
class CashFlow:
    payment_date: date
    year_fraction: Decimal
    amount: Decimal


@dataclass(frozen=True)
class ValuationResult:
    bond_id: str
    clean_price: Decimal
    dirty_price: Decimal
    accrued_interest: Decimal
    yield_to_maturity: Decimal
    macaulay_duration: Decimal
    modified_duration: Decimal
    convexity: Decimal
    elasticity_price_impact_pct: Decimal
    estimated_demand_change_pct: Decimal
    cash_flows: list[CashFlow]