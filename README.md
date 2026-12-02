# Steady Income Strategy — a volatility-targeted dividend portfolio

Backtest notebook for a **2270 Financial Modeling** group assignment (Moodle group: **Group_BI**).
It builds and tests a volatility-targeted allocation between a dividend ETF and short-term
Treasuries for a retiree who needs steady income and limited downside, and compares it against a
fixed-mix benchmark and the broad stock market.

## Strategy in one paragraph

**Client:** a retiree who withdraws 4% of savings a year and can accept a loss of at most 10% in a
bad year. **Assets:** `VYM` (Vanguard High Dividend Yield ETF) and `SHV` (iShares Short Treasury
Bond ETF). **Rule:** at the end of each month, the stock share for the next month is

```
w_t = min( w_max, target_vol / vol_t-1 )
```

where `vol_t-1` is the annualized volatility of `VYM` over the trailing 126 trading days, known
*before* the month starts. `target_vol = 5%` comes directly from the client's loss tolerance (a
"bad year" = 2 standard deviations, so 10% / 2 = 5%); `w_max = 60%` caps the stock share at the
classic 60/40 balanced-portfolio level, with no leverage. The rest is held in `SHV`. Costs: 10bp of
the value traded, charged monthly.

**Benchmark:** the same two assets in a **fixed** mix, with the fixed stock share set from the
pre-2008 volatility of the S&P 500 (`SPY`) using the same formula — so the benchmark's share is
chosen without hindsight. A second comparison is against the S&P 500 itself.

## What the notebook covers

1. Setup and parameters (every assumption justified, nothing hard-coded further down)
2. Data and four explicit data-quality checks
3. The allocation rule and its timing (no look-ahead)
4. Backtest engine, step by step, with a function that reproduces it exactly
5. Cumulative performance vs. benchmarks, both starting at 1
6. Performance measures: return, volatility, Sharpe, alpha, beta, information ratio, max drawdown
   (cross-checked against the `quantstats` package) and an illustrative EU risk class (1–7)
7. Risk over time: rolling realized volatility vs. target, and drawdowns through three stress
   periods (2008–09, COVID-19, the 2022 inflation shock)
8. Rebalancing and transaction costs, including a cost-sensitivity sweep
9. Retirement outcome on the actual historical path (constant, inflation-linked withdrawals)
10. Monte Carlo retirement test: 10,000 paired 30-year retirements using a block bootstrap
11. Robustness: target volatility, window length, cap, signal lag, costs, and VYM vs. SPY as the
    equity holding
12. Limitations and use of AI

See the table near the top of the notebook for exactly which section answers which assignment
requirement.

## Data sources

- **Yahoo Finance** (`yfinance`): daily adjusted prices for `VYM`, `SHV` and `SPY` (`auto_adjust=True`,
  so dividends are reinvested in the price series).
- **FRED**: 3-month T-bill rate (`TB3MS`) and CPI (`CPIAUCSL`), via the FRED CSV endpoint — no API
  key needed.

No data files are checked into the repo; everything is downloaded at run time, and only 3 tickers
are needed, so the notebook runs end-to-end in well under a minute.

## How to run

Open the notebook in Google Colab and choose **Runtime → Run all** — no setup needed. Locally:

```bash
pip install -r requirements.txt
jupyter notebook Group_BI_Financial_Modeling.ipynb
```

## Key assumptions

- Daily log returns measure volatility; monthly **simple** returns aggregate the two assets
  (correct for a portfolio, unlike log returns), then the portfolio's monthly return is converted
  to a log return for cumulative performance and all performance measures.
- Annualization: mean × 12, volatility × √12 (monthly data); beta is **not** annualized.
- Sharpe = annualized mean excess return / annualized volatility of excess return.
- Alpha/beta from OLS of (r − rf) on (benchmark − rf); information ratio = annualized active
  return / annualized tracking error.
- The risk-free rate of a month is the T-bill rate of the *previous* month (known in advance).

## Limitations (see Section 12 for full discussion)

- **Look-ahead bias:** the stock share uses only prices up to the end of the previous month; the
  benchmark's fixed share uses only pre-2008 data. Execution at that day's close is slightly
  optimistic — Section 11 shows the result with a one-month-older signal.
- **Survivorship/selection:** holding funds rather than individual stocks avoids most survivorship
  bias, but `VYM` and `SHV` were picked in 2026 knowing both funds survived and stayed liquid.
- **Sample period:** 2008–2025 starts with the financial crisis (favours a risk-cutting rule) and
  includes years of near-zero rates (penalizes the Treasury sleeve).
- **Volatility is measured, not known:** the rule reacts to the trailing 6 months, so a sudden
  crash after a calm period (e.g. February 2020) hits the portfolio at a high stock share.
- Concentration in US assets; taxes and fund fees beyond the stated transaction cost are not
  modelled.

## Repository contents

- `Group_BI_Financial_Modeling.ipynb` — the full backtest notebook.
- `requirements.txt` — Python dependencies to run it locally.
