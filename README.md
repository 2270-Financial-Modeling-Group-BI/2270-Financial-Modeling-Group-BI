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
chosen without hindsight. Further comparisons: the S&P 500 itself and the Vanguard Target
Retirement Income Fund (`VTINX`), a real fund built for retirees.

## What the notebook covers

1. Setup and parameters (every assumption justified, nothing hard-coded further down)
2. Data and four explicit data-quality checks
3. The allocation rule and its timing (no look-ahead)
4. Backtest engine, step by step, with a function that reproduces it exactly
5. Cumulative performance vs. benchmarks, both starting at 1
6. Performance measures: return, volatility, Sharpe (with its standard error), alpha (with its
   t-statistic), beta, information ratio, max drawdown, against three benchmarks (static mix,
   S&P 500, VTINX), cross-checked against the `quantstats` package; an illustrative EU risk class
   (1–7); and two diagnostic static mixes: one with the strategy's average stock share, one with
   the strategy's maximum drawdown (is the lower risk just fewer stocks?)
7. Risk over time: rolling realized volatility vs. target, drawdowns through three stress
   periods (2008–09, COVID-19, the 2022 inflation shock), and a day-by-day drawdown check of the
   client's 10% loss limit
8. Rebalancing and transaction costs, including a cost-sensitivity sweep
9. Retirement outcome on the actual historical path (constant, inflation-linked withdrawals) and
   the cash income the funds pay out compared with the 4% withdrawal; plus a sequence-of-returns test
   (the same monthly returns worst-first vs. best-first, Lecture 5 homework)
10. Monte Carlo retirement test: 10,000 paired 30-year retirements; 12-month block bootstrap as the
    base case, single-month bootstrap and normal distribution for comparison; withdrawal rates from
    3% to 5%. The withdrawal decision runs in three steps: Step 1 tests the 4% rule of thumb against
    the criterion (money lasts 30 years in at least 90% of simulations); Step 2 derives the highest
    sustainable rate, checks higher-risk variants against the 10% loss limit (month-end; daily value
    shown) and sets `WD_RECOMMENDED`; Step 3 compares 4% with the recommended rate (other simulation
    methods, history, worst order of returns)
11. Robustness: target volatility, window length, cap, signal lag, costs, other stock funds (SPY,
    DVY, SDY), sub-periods (2008–2015 / 2016–2025), and a "road not taken": picking dividend
    stocks ourselves from today's S&P 500 list, which shows survivorship bias in our own data
12. Limitations and use of AI
13. Guide for the prospectus: what changed since the first prospectus (section by section), the
    line of argument, what the prospectus must not claim, and a printout of all key numbers of the run

See the table near the top of the notebook for exactly which section answers which assignment
requirement.

## Data sources

- **Yahoo Finance** (`yfinance`): daily adjusted prices for `VYM`, `SHV`, `SPY`, `VTINX`, `DVY` and
  `SDY` (`auto_adjust=True`, so dividends are reinvested in the price series); unadjusted prices
  and distributions of `VYM`, `SHV` and `SPY` for the income yield; and, for the stock-picking
  comparison only, prices and dividends of about 500 S&P 500 stocks.
- **FRED**: 3-month T-bill rate (`TB3MS`) and CPI (`CPIAUCSL`), via the FRED CSV endpoint — no API
  key needed.

No data files are checked into the repo; everything is downloaded at run time. The main analysis
needs six tickers and runs in about a minute; the stock-picking comparison in Section 11 downloads
about 500 tickers and adds several minutes. Set `RUN_STOCK_PICKING = False` in that section to
skip it.

## How to run

Open the notebook in Google Colab and choose **Runtime → Run all** — no setup needed:
<https://colab.research.google.com/github/2270-Financial-Modeling-Group-BI/2270-financial-modeling-group-bi/blob/main/Group_BI_Financial_Modeling.ipynb>

Locally:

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
- Alpha/beta from OLS of (r − rf) on (benchmark − rf), with the t-statistic of alpha; information
  ratio = annualized active return / annualized tracking error.
- Standard error of the Sharpe ratio ≈ √((1 + SR²/2) / years) (Lo, 2002), about 0.25 for 18 years.
- The risk-free rate of a month is the T-bill rate of the *previous* month (known in advance).

## Limitations (see Section 12 for full discussion)

- **Look-ahead bias:** the stock share uses only prices up to the end of the previous month; the
  benchmark's fixed share uses only pre-2008 data. Execution at that day's close is slightly
  optimistic — Section 11 shows the result with a one-month-older signal.
- **Survivorship/selection:** holding funds rather than individual stocks avoids most survivorship
  bias, but `VYM` and `SHV` were picked in 2026 knowing both funds survived and stayed liquid.
  Section 11 shows the bias directly: stocks picked from today's S&P 500 list look better in the
  backtest than an investor could have achieved.
- **Sample period:** 2008–2025 starts with the financial crisis (favours a risk-cutting rule) and
  includes years of near-zero rates (penalizes the Treasury sleeve).
- **Volatility is measured, not known:** the rule reacts to the trailing 6 months, so a sudden
  crash after a calm period (e.g. February 2020) hits the portfolio at a high stock share.
- Concentration in US assets. Fund fees are already included in the fund prices; taxes are not
  modelled.
- Performance measures use month-end values; Section 7 checks the drawdown day by day.

## Repository contents

- `Group_BI_Financial_Modeling.ipynb` — the full backtest notebook.
- `requirements.txt` — Python dependencies to run it locally.

The investor prospectus is submitted separately on Moodle.

## Use of generative AI

Parts of the code and text were written with the help of Claude (Anthropic). The full disclosure
(tools, purpose, and how the group checked the outputs) is in Section 12 of the notebook and in the
prospectus.

## Optional app

An interactive version of the strategy is in [`app/`](app/) (Streamlit). The user can change the target
volatility, the volatility window, the cap, the signal lag, trading costs and the withdrawal assumptions, and
sees performance, risk and retirement results against the benchmarks. The calculations in `app/strategy.py`
are taken from the notebook, so the default settings give the same numbers as the notebook and the prospectus.

- Run locally: `pip install -r app/requirements.txt` and `streamlit run app/app.py` (from the repository root)
- Deployed app: *URL to be added after deployment on Streamlit Community Cloud*
