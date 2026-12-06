Submission Header: Problem 1 - High-Precision Bond Pricing Engine
Candidate Name: Nirmal A
Institution & Roll NO: VIT | 23BCY10013
GitHub Repository Link: https://github.com/ob-luda/High-Precision-Bond-Pricing-Engine-
Target Commit Hash: 687a1050c1754184b0fca306b704631a28f9e084

## 1. Problem Definition
Fixed-income valuation requires deterministic, audit-grade precision across heterogeneous bond term sheets. Standard IEEE-754 floating-point arithmetic introduces cumulative representation drift over multi-year coupon schedules, while calendar edge cases (leap years, month-end dates) distort accrued interest. The objective is to construct a high-throughput pricing engine supporting `ACT/365`, `30/360`, and `ACT/ACT` (ISDA) day-count conventions, backward schedule generation, clean/dirty pricing, Macaulay/modified duration, convexity, implied yield-to-maturity (YTM) inversion, and demand elasticity sensitivity under yield shocks.

## 2. Solution Approach with Usecase
1. **Contract Validation:** `BondSpec` validates positive face value, non-negative coupon rates, valid payment frequencies ($f \in \{1, 2, 4, 12\}$), and strict chronological ordering ($\text{issue} \le \text{settlement} < \text{maturity}$).
2. **Schedule & Accrual Resolution:** Coupon dates are stepped backward from maturity to preserve terminal alignment, clamped to valid calendar month lengths, and converted to exact year fractions.
3. **Discounted Cash-Flow Valuation:** Remaining coupons and principal are discounted using 38-digit `Decimal` arithmetic.
4. **Sensitivity & Yield Inversion:** Duration, convexity, $+25\text{ bps}$ elasticity-driven demand shifts, and roundtrip implied YTM are computed.
5. **Verification:** Automated `pytest` suites and containerized CLI runs validate financial invariants end-to-end.

**Trade-off:** Enforcing 38-digit `Decimal` precision over native `float64` trades raw CPU throughput for exact accounting parity and zero binary floating-point drift.

## 3. User Interface Design
A deterministic CLI (`python -m src.cli`) serves as the primary interface, running built-in benchmark instruments by default or ingesting external JSON bond portfolios via `--input <path.json>` and outputting structured JSON with valuations, roundtrip YTM errors, and latency percentiles.

## 4. System Architecture & Technical Approach
- **Mathematical Formulation:**
  $$P_{\text{dirty}} = \sum_{i=1}^{N} \frac{CF_i}{(1 + y/f)^{t_i \cdot f}}, \quad P_{\text{clean}} = P_{\text{dirty}} - AI$$
  Macaulay duration, modified duration ($D_{\text{mod}} = D_{\text{mac}} / (1 + y/f)$), and convexity are computed in a single pass over discounted cash flows. Demand sensitivity under a $+25\text{ bps}$ yield shock is modeled as $\Delta Q\% = \varepsilon_p \cdot \Delta P\%$.
- **Data Structures & Primitives:** Frozen Python dataclasses (`BondSpec`, `CashFlow`, `ValuationResult`) enforce immutability. Bracketed bisection (`implied_yield_from_clean_price`, 120 max iterations, $10^{-12}$ tolerance) guarantees monotonic YTM convergence without Newton-Raphson derivative instabilities.

## 5. Invariants, Concurrency & Edge Conditions
- **System Invariants:**
  1. Strict price-yield monotonicity ($\partial P / \partial y < 0$).
  2. Exact post-rounding accounting identity: `dirty_price` and `accrued_interest` are quantized first (`ROUND_HALF_UP` to 6 decimal places), and `clean_price` is derived as `dirty_price - accrued_interest` to prevent independent rounding drift.
  3. Roundtrip YTM inversion error $< 10^{-5}$ across all day-count conventions.
- **Edge & Adversarial Cases:** Leap-year Feb 29 maturities, 31st-of-month backward stepping, par bonds settled on coupon dates ($AI = 0$), and invalid inputs (negative coupons, zero face value, inverted dates, unsupported frequencies).

## 6. Empirical Benchmarks & Performance Metrics
- **Environment:** Python 3.11.11-slim Docker container (`desktop-linux`), 500 valuations across `ACT/365`, `30/360`, and `ACT/ACT` instruments (`YUBI-GOV-2031`, `YUBI-CORP-2029`, `YUBI-ISDA-2030`).
- **Measured Metrics:**
  - Total runtime: **0.4413 s** (well within the 3-minute budget)
  - Throughput: **1,132.94 valuations/sec**
  - Latency percentiles: **p50 = 0.8122 ms**, **p95 = 1.6726 ms**, **p99 = 2.4541 ms**
  - Roundtrip YTM error: **$6.98 \times 10^{-12}$** (`ACT/365`) to **$2.96 \times 10^{-10}$** (`30/360`)

## 7. Trade-Off Analysis & Scalability Limits
- **Trade-off:** Arbitrary-precision `Decimal` exponentiation (`one_plus_r ** (-periods)`) guarantees institutional accounting accuracy at the cost of higher per-call CPU overhead compared to vectorized `float64`.
- **10x–100x Bottleneck & Remediation:** At 10x+ portfolio scale, repeated backward date generation and single-threaded `Decimal` power operations become primary bottlenecks. Remediation involves memoizing immutable `(all_dates, cash_flows)` schedules via `functools.lru_cache` and parallelizing independent instrument valuations across worker processes (`ProcessPoolExecutor`).

## 8. AI Assistance Audit Log
- **Tools Used:** Gemini LLM engineering assistant.
- **Flawed Logic Diagnosed & Fixed:**
  1. *Independent Quantization Drift:* Initial pricing quantized `dirty_price`, `accrued_interest`, and `clean_price` separately, risking $10^{-6}$ rounding discrepancies in `dirty == clean + accrued`. Fixed by quantizing `dirty` and `accrued` first and defining `clean = dirty - accrued`.
  2. *Dockerfile Editable Install Order:* Running `pip install -e ".[dev]"` before copying `src/` caused `setuptools` to fail on missing `egg_base`. Fixed by copying `src/` prior to editable package installation.