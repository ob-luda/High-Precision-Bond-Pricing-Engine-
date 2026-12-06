# High-Precision Bond Pricing Engine

A deterministic, high-throughput fixed-income valuation engine engineered for exact decimal precision, multi-convention day-count accruals, cash-flow schedule generation, yield-to-maturity (YTM) inversion, risk sensitivities, and price elasticity of demand modeling.

---

## One-Command Execution

Run the entire build, invariant verification, and valuation pipeline end-to-end on sample evaluation data in a single command (executes in under 30 seconds, well within the 3-minute requirement):

### Docker (Recommended)

* **Linux / macOS / WSL:**
  ```bash
  docker build -t yubi-bond-engine . && docker run --rm yubi-bond-engine
  ```
* **Windows PowerShell:**
  ```powershell
  docker build -t yubi-bond-engine . ; if ($LASTEXITCODE -eq 0) { docker run --rm yubi-bond-engine }
  ```

### Local Python Environment (Python 3.11+)

* **Linux / macOS / WSL:**
  ```bash
  python -m pip install --no-cache-dir -e ".[dev]" && python -m pytest -v && python -m src.cli
  ```
* **Windows PowerShell:**
  ```powershell
  python -m pip install --no-cache-dir -e ".[dev]" ; if ($LASTEXITCODE -eq 0) { python -m pytest -v } ; if ($LASTEXITCODE -eq 0) { python -m src.cli }
  ```

---

## Repository Architecture

```text
High-Precision-Bond-Pricing-Engine-/
├── README.md              # Architectural execution flow, setup, and run commands
├── SUBMISSION.md          # Engineering report, benchmarks, invariants, and trade-offs
├── Dockerfile             # Reproducible container build definition
├── pyproject.toml         # Pinned build and test dependencies
├── src/
│   ├── __init__.py
│   ├── models.py          # Immutable domain models (BondSpec, CashFlow, ValuationResult)
│   ├── daycount.py        # ACT/365, 30/360, ACT/ACT year fractions & backward schedule builder
│   ├── pricing.py         # DCF pricer, accrued interest, duration, convexity, YTM solver
│   ├── benchmarks.py      # Latency percentile (p50/p95/p99) and throughput profiler
│   └── cli.py             # CLI entrypoint supporting default and external JSON portfolios
└── tests/
    └── test_invariants.py # Automated unit, edge-case, and financial invariant test suite
```

---

## Architectural Execution Flow

1. **Contract & Term-Sheet Validation (`src/models.py`):**
   Incoming bond parameters are validated inside frozen `BondSpec` dataclasses, enforcing positive face value, non-negative coupon rate, valid payment frequencies ($f \in \{1, 2, 4, 12\}$), and strict chronological ordering ($\text{issue\_date} \le \text{settlement\_date} < \text{maturity\_date}$).
2. **Schedule & Day-Count Resolution (`src/daycount.py`):**
   Coupon dates are generated backward from `maturity_date` so terminal cash flows align cleanly, with calendar month-end day clamping (handling Feb 29 leap years and 31st-of-month schedules). Cash flows strictly after `settlement_date` are mapped to exact year fractions under `ACT/365`, `30/360`, or `ACT/ACT` (ISDA).
3. **High-Precision DCF & Accounting Engine (`src/pricing.py`):**
   Discounting runs under 38-digit `decimal.Decimal` arithmetic (`ROUND_HALF_UP`). `dirty_price` and `accrued_interest` are quantized first before deriving `clean_price = dirty_price - accrued_interest`, guaranteeing exact post-rounding accounting parity.
4. **Risk Sensitivities, Elasticity & YTM Inversion (`src/pricing.py`):**
   Computes Macaulay duration, modified duration, convexity, and price elasticity of demand response ($\Delta Q\% = \varepsilon_p \cdot \Delta P\%$) under a $+25\text{ bps}$ yield shock, alongside bracketed bisection (`implied_yield_from_clean_price`) to verify roundtrip YTM convergence.
5. **Profiling & Structured Reporting (`src/benchmarks.py`, `src/cli.py`):**
   Executes multi-iteration latency (`p50`, `p95`, `p99`) and throughput (`valuations/sec`) benchmarks and outputs deterministic JSON results.

---

## CLI Usage & Out-of-Sample Portfolio Evaluation

Run the default deterministic benchmark portfolio (500 iterations):
```bash
python -m src.cli
```

Evaluate custom out-of-sample bond portfolios from a JSON file and adjust benchmark iterations:
```bash
python -m src.cli --input portfolio.json --bench-iters 1000
```

### Sample JSON Input Schema (`portfolio.json`)
```json
[
  {
    "bond_id": "CORP-2030-A",
    "face_value": "1000.00",
    "coupon_rate": "0.0750",
    "frequency": 2,
    "issue_date": "2025-06-15",
    "maturity_date": "2030-06-15",
    "settlement_date": "2026-12-01",
    "day_count": "ACT/365",
    "demand_elasticity": "-0.85",
    "ytm": "0.0710"
  }
]
```

---

## Automated Invariant & Edge-Case Verification

Run the test suite locally or inside Docker to verify strict price-yield monotonicity, clean/dirty/accrued accounting parity, par-bond boundary behavior, leap-year schedules, and adversarial input rejection:

```bash
# Local
python -m pytest -v

# Docker
docker run --rm yubi-bond-engine python -m pytest -v
```