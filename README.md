# High-Precision Bond Pricing Engine

A deterministic, high-throughput fixed-income valuation engine engineered for exact decimal precision, multi-convention day-count accruals, cash-flow schedule generation, yield-to-maturity (YTM) inversion, risk sensitivities, and price elasticity of demand modeling.

---

## Key Capabilities

* **38-Digit Decimal Precision:** Uses Python's `decimal.Decimal` (`prec = 38`, `ROUND_HALF_UP`) across all discounting and accrual calculations to eliminate IEEE-754 floating-point drift.
* **Day-Count Conventions:** Supports `ACT/365`, `30/360`, and `ACT/ACT` (ISDA leap-year split) with backward schedule generation from maturity and automatic month-end clamping.
* **Complete Valuation & Risk Metrics:** Computes clean price, dirty price, accrued interest, Macaulay duration, modified duration, convexity, and demand elasticity sensitivity under a +25 bps yield shock.
* **Implied Yield Solver:** Uses bracketed bisection (`implied_yield_from_clean_price`) for guaranteed monotonic convergence without derivative division-by-zero edge cases.
* **Batch & Dynamic Input Support:** Evaluates built-in benchmark instruments out of the box or ingests external JSON bond portfolios via `--input`.

---

## Repository Structure

```text
High-Precision-Bond-Pricing-Engine-/
├── README.md              # Architecture overview and execution instructions
├── SUBMISSION.md          # Technical specification, benchmarks, and trade-off analysis
├── Dockerfile             # Reproducible container build definition
├── pyproject.toml         # Pinned build and test dependencies
├── src/
│   ├── __init__.py
│   ├── models.py          # Immutable domain models (BondSpec, CashFlow, ValuationResult)
│   ├── daycount.py        # ACT/365, 30/360, ACT/ACT year fractions & backward schedule builder
│   ├── pricing.py         # DCF pricer, accrued interest, duration, convexity, YTM solver
│   ├── benchmarks.py      # Latency percentile (p50/p95/p99) and throughput profiler
│   └── cli.py             # CLI entrypoint supporting default and JSON file portfolios
└── tests/
    └── test_invariants.py # Automated unit, boundary, and financial invariant test suite
