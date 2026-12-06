from __future__ import annotations

from datetime import date
from decimal import Decimal, ROUND_HALF_UP, getcontext

from src.daycount import generate_schedule, year_fraction
from src.models import BondSpec, ValuationResult

getcontext().prec = 38
SIX_DP = Decimal("0.000001")


def _q(val: Decimal, quantum: Decimal = SIX_DP) -> Decimal:
    return val.quantize(quantum, rounding=ROUND_HALF_UP)


def compute_accrued_interest(spec: BondSpec, all_coupon_dates: list[date]) -> Decimal:
    prev_dates = [dt for dt in all_coupon_dates if dt <= spec.settlement_date]
    prev_coupon_date = prev_dates[-1] if prev_dates else spec.issue_date
    next_coupon_date = next(dt for dt in all_coupon_dates if dt > spec.settlement_date)

    accrued_yf = year_fraction(prev_coupon_date, spec.settlement_date, spec.day_count)
    period_yf = year_fraction(prev_coupon_date, next_coupon_date, spec.day_count)
    if period_yf <= Decimal("0"):
        return Decimal("0")

    period_coupon = (spec.face_value * spec.coupon_rate) / Decimal(spec.frequency)
    return period_coupon * (accrued_yf / period_yf)


def price_from_yield(spec: BondSpec, ytm: Decimal) -> ValuationResult:
    if ytm <= Decimal("-0.99"):
        raise ValueError("ytm must be greater than -0.99")

    all_dates, cash_flows = generate_schedule(
        issue_date=spec.issue_date,
        maturity_date=spec.maturity_date,
        settlement_date=spec.settlement_date,
        face_value=spec.face_value,
        coupon_rate=spec.coupon_rate,
        frequency=spec.frequency,
        convention=spec.day_count,
    )

    freq = Decimal(spec.frequency)
    one_plus_r = Decimal("1") + (ytm / freq)

    dirty_raw = Decimal("0")
    mac_numerator = Decimal("0")
    conv_numerator = Decimal("0")

    for cf in cash_flows:
        periods = cf.year_fraction * freq
        pv = cf.amount * (one_plus_r ** (-periods))
        dirty_raw += pv
        mac_numerator += cf.year_fraction * pv
        conv_numerator += pv * periods * (periods + Decimal("1"))

    accrued_raw = compute_accrued_interest(spec, all_dates)

    # Quantize dirty & accrued first so dirty_price == clean_price + accrued_interest holds identically
    dirty_q = _q(dirty_raw)
    accrued_q = _q(accrued_raw)
    clean_q = dirty_q - accrued_q

    mac_duration = mac_numerator / dirty_raw if dirty_raw > Decimal("0") else Decimal("0")
    mod_duration = mac_duration / one_plus_r
    convexity = conv_numerator / (dirty_raw * (one_plus_r ** 2) * (freq ** 2))

    # +25 bps (+0.0025) yield shock for price elasticity of demand
    shocked_one_plus_r = Decimal("1") + ((ytm + Decimal("0.0025")) / freq)
    shocked_dirty = sum(
        (cf.amount * (shocked_one_plus_r ** (-(cf.year_fraction * freq))) for cf in cash_flows),
        Decimal("0"),
    )
    shocked_clean = _q(shocked_dirty) - accrued_q

    price_impact_pct = (
        ((shocked_clean - clean_q) / clean_q) * Decimal("100")
        if clean_q > Decimal("0")
        else Decimal("0")
    )
    demand_change_pct = spec.demand_elasticity * price_impact_pct

    return ValuationResult(
        bond_id=spec.bond_id,
        clean_price=clean_q,
        dirty_price=dirty_q,
        accrued_interest=accrued_q,
        yield_to_maturity=_q(ytm),
        macaulay_duration=_q(mac_duration),
        modified_duration=_q(mod_duration),
        convexity=_q(convexity),
        elasticity_price_impact_pct=_q(price_impact_pct),
        estimated_demand_change_pct=_q(demand_change_pct),
        cash_flows=cash_flows,
    )


def implied_yield_from_clean_price(
    spec: BondSpec,
    target_clean_price: Decimal,
    tol: Decimal = Decimal("1e-12"),
    max_iter: int = 120,
) -> Decimal:
    if target_clean_price <= Decimal("0"):
        raise ValueError("target_clean_price must be positive")

    low = Decimal("-0.50")
    high = Decimal("2.00")

    for _ in range(max_iter):
        mid = (low + high) / Decimal("2")
        res = price_from_yield(spec, mid)
        diff = res.clean_price - target_clean_price
        if abs(diff) <= tol:
            return mid
        if res.clean_price > target_clean_price:
            low = mid
        else:
            high = mid

    return (low + high) / Decimal("2")


def default_sample_bonds() -> list[tuple[BondSpec, Decimal]]:
    return [
        (
            BondSpec(
                bond_id="YUBI-GOV-2031",
                face_value=Decimal("1000.00"),
                coupon_rate=Decimal("0.0725"),
                frequency=2,
                issue_date=date(2025, 11, 1),
                maturity_date=date(2031, 11, 1),
                settlement_date=date(2026, 12, 1),
                day_count="ACT/365",
                demand_elasticity=Decimal("-0.75"),
            ),
            Decimal("0.0700"),
        ),
        (
            BondSpec(
                bond_id="YUBI-CORP-2029",
                face_value=Decimal("1000.00"),
                coupon_rate=Decimal("0.0850"),
                frequency=4,
                issue_date=date(2026, 3, 15),
                maturity_date=date(2029, 12, 15),
                settlement_date=date(2026, 12, 1),
                day_count="30/360",
                demand_elasticity=Decimal("-1.20"),
            ),
            Decimal("0.0820"),
        ),
        (
            BondSpec(
                bond_id="YUBI-ISDA-2030",
                face_value=Decimal("1000.00"),
                coupon_rate=Decimal("0.0680"),
                frequency=2,
                issue_date=date(2026, 1, 15),
                maturity_date=date(2030, 1, 15),
                settlement_date=date(2026, 12, 1),
                day_count="ACT/ACT",
                demand_elasticity=Decimal("-0.95"),
            ),
            Decimal("0.0695"),
        ),
    ]