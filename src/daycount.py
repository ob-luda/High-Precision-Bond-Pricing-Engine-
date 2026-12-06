from __future__ import annotations

import calendar
from datetime import date, timedelta
from decimal import Decimal, getcontext

from src.models import DayCountConvention, CashFlow

getcontext().prec = 38


def _act_act_isda(start: date, end: date) -> Decimal:
    if start.year == end.year:
        days_in_year = Decimal("366") if calendar.isleap(start.year) else Decimal("365")
        return Decimal((end - start).days) / days_in_year

    total = Decimal("0")
    end_of_start_year = date(start.year + 1, 1, 1)
    days_first = Decimal((end_of_start_year - start).days)
    denom_first = Decimal("366") if calendar.isleap(start.year) else Decimal("365")
    total += days_first / denom_first

    for yr in range(start.year + 1, end.year):
        total += Decimal("1")

    start_of_end_year = date(end.year, 1, 1)
    days_last = Decimal((end - start_of_end_year).days)
    denom_last = Decimal("366") if calendar.isleap(end.year) else Decimal("365")
    total += days_last / denom_last
    return total


def year_fraction(start: date, end: date, convention: DayCountConvention) -> Decimal:
    if end < start:
        raise ValueError("end date must not be before start date")
    if start == end:
        return Decimal("0")

    if convention == "ACT/365":
        return Decimal((end - start).days) / Decimal("365")

    if convention == "ACT/ACT":
        return _act_act_isda(start, end)

    if convention == "30/360":
        d1 = min(start.day, 30)
        d2 = 30 if (d1 == 30 and end.day == 31) else min(end.day, 30)
        days_360 = (
            (end.year - start.year) * 360
            + (end.month - start.month) * 30
            + (d2 - d1)
        )
        return Decimal(max(days_360, 0)) / Decimal("360")

    raise ValueError(f"Unsupported day count convention: {convention}")


def generate_schedule(
    issue_date: date,
    maturity_date: date,
    settlement_date: date,
    face_value: Decimal,
    coupon_rate: Decimal,
    frequency: int,
    convention: DayCountConvention,
) -> tuple[list[date], list[CashFlow]]:
    months_step = 12 // frequency
    cur_year, cur_month, cur_day = maturity_date.year, maturity_date.month, maturity_date.day
    backward_dates: list[date] = []

    while True:
        next_month_first = date(cur_year + (cur_month // 12), (cur_month % 12) + 1, 1)
        last_day_of_month = (next_month_first - timedelta(days=1)).day
        dt = date(cur_year, cur_month, min(cur_day, last_day_of_month))
        if dt <= issue_date:
            break
        backward_dates.append(dt)
        total_months = cur_year * 12 + (cur_month - 1) - months_step
        cur_year, cur_month = divmod(total_months, 12)
        cur_month += 1

    backward_dates.reverse()
    future_dates = [dt for dt in backward_dates if dt > settlement_date]
    if not future_dates:
        raise ValueError("No future coupon dates after settlement_date")

    coupon_per_period = (face_value * coupon_rate) / Decimal(frequency)
    cash_flows: list[CashFlow] = []
    for idx, dt in enumerate(future_dates):
        yf = year_fraction(settlement_date, dt, convention)
        amount = coupon_per_period + (face_value if idx == len(future_dates) - 1 else Decimal("0"))
        cash_flows.append(CashFlow(payment_date=dt, year_fraction=yf, amount=amount))

    return backward_dates, cash_flows