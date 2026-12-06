#### `SUBMISSION.md`
```markdown
Submission Header: Problem 1 - High-Precision Bond Pricing Engine
Candidate Name: Nirmal A
Roll No: VIT | 23BCY10013
GitHub Repository Link: https://github.com/ob-luda/yubi-challenge-1
Target Commit Hash: 0000000000000000000000000000000000000000

## 1. Problem Definition
The engine prices fixed-income bonds deterministically across `ACT/365` and `30/360` day-count conventions, multi-frequency cash-flow schedules, clean/dirty pricing, Macaulay/modified duration, convexity, implied YTM inversion, and demand elasticity sensitivity under a +25 bps rate shock.

## 2. Solution Appr# High-Precision Bond Pricing Engine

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
yubi-challenge-1/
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
    └── test_invariants.py # Automated unit, boundary, and financial invariant test suiteoach with Usecase
1. Validate bond terms and dates at construction (`BondSpec`).
2. Generate remaining coupon and principal cash flows after `settlement_date`.
3. Discount cash flows with `decimal.Decimal` at 38-digit precision to avoid IEEE-754 floating-point drift.
4. Compute accrued interest, clean/dirty prices, duration, convexity, and elasticity-driven quantity sensitivity.
5. Run CLI output and `pytest` invariant verification.

Trade-off: Using 38-digit `Decimal` instead of `float` trades raw CPU speed for exact decimal accounting and zero float representation drift; acceptable for high-precision valuation batches.

## 3. User Interface Design
Command-line JSON output (`python -m src.cli`) exposing clean/dirty prices, accrued interest, roundtrip YTM error, duration, convexity, elasticity-based demand impact, and benchmark latency/throughput metrics.

## 4. System Architecture & Technical Approach
- Formulation: Discounted cash-flow valuation $P_{\text{dirty}} = \sum_{t} \frac{CF_t}{(1 + y/f)^{n_t}}$, $P_{\text{clean}} = P_{\text{dirty}} - AI$, and $\Delta Q\% \approx \varepsilon_p \cdot \Delta P\%$.
- Data Structures & Primitives: Frozen dataclasses (`BondSpec`, `CashFlow`, `ValuationResult`) and `decimal.Decimal` with `ROUND_HALF_UP`. Bisection (`implied_yield_from_clean_price`) guarantees bracketed convergence without derivative division-by-zero issues.

## 5. Invariants, Concurrency & Edge Conditions
- Invariants: Strict price-yield monotonicity, $P_{\text{dirty}} = P_{\text{clean}} + AI$, roundtrip YTM recovery, and immutable inputs.
- Edge Conditions & Adversarial Inputs: Reversed maturity/issue dates, settlement outside schedule bounds, negative coupon/face values, month-end day clamping (`30/360`), and yield shocks.

## 6. Empirical Benchmarks & Performance Metrics
- Environment: Python 3.11+ single-process execution on standard sample schedules (`YUBI-GOV-2031`, `YUBI-CORP-2029`), 500 valuations per benchmark run.
- Metrics: Reported dynamically via `src/benchmarks.py` (`total_seconds`, `throughput_per_sec`, `p50_ms`, `p95_ms`, `p99_ms`), completing well within the 3-minute execution budget.

## 7. Trade-Off Analysis & Scalability Limits
- Trade-Off: High-precision `Decimal` exponentiation vs. vectorized `float64`/C extensions.
- 10x Bottleneck & Remediation: Repeated schedule generation and `Decimal` power calls across large portfolios; remediate with schedule caching, worker multiprocessing across independent bonds, and batch precomputation.

## 8. AI Assistance Audit Log
- Tool Used: Gemini code assistant.
- Bug Diagnosed & Fix: Early date stepping from maturity date risked `ValueError: day is out of range for month` on month-end dates (e.g., March 31 stepping back to February). Fixed by clamping target day to the actual last day of each stepped calendar month before constructing `date`.