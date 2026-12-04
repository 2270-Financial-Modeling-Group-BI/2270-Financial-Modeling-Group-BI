# App — Volatility-Managed Dividend Income Strategy

Interactive Streamlit front-end for the strategy backtested in
`../Volatility_Managed_Dividend_Strategy_v2.ipynb`.

**Status:** working app. `strategy.py` is a direct port of the notebook's
backtest engine (same investable universe, dividend-sleeve selection,
volatility-targeting rule, performance measures, and Monte Carlo retirement
simulation) — with the notebook's base-case parameters, this app reproduces
the notebook's numbers. The assumptions the app lets you change (sidebar)
are a subset of the notebook's own parameters, so results stay consistent
with it for any setting.

## Run it

```bash
pip install -r app/requirements.txt
streamlit run app/app.py
```

The first run downloads daily prices and dividends for the S&P 500
universe plus SHV/SPY/VYM/VTINX from Yahoo Finance, and the risk-free rate
and CPI from FRED; this is cached for 24 hours.

## What you can change

- Target volatility, volatility window, equity share bounds, no-trade band,
  and transaction cost — the volatility-targeting rule's own parameters.
- The retirement withdrawal rate and number of simulated retirements used
  in the Monte Carlo ruin-probability estimate.

## What it shows

1. Headline result: annualized return, probability the money lasts a
   30-year retirement, and maximum drawdown vs. the VTINX reference.
2. Cumulative performance vs. a fixed 30/70 version of the same sleeve, a
   30/70 SPY/SHV benchmark, VTINX, and the S&P 500.
3. Performance table (return, CAGR, volatility, Sharpe, drawdown, SRRI
   class) and relative measures (alpha with t-statistic, beta, information
   ratio, tracking error) vs. the benchmark.
4. How the rule allocates: the current dividend-sleeve rule in words, and
   the equity share over time.
5. Retirement-simulation detail for every portfolio shown.

## Files

| File | Content |
|---|---|
| `app.py` | Streamlit user interface |
| `strategy.py` | Data download, universe/sleeve construction, backtest engine, performance measures, Monte Carlo — ported from the notebook |
| `requirements.txt` | Python packages |
| `.streamlit/config.toml` | Colours and light theme |

## Data

Yahoo Finance via `yfinance` (S&P 500 constituents, SHV, SPY, VYM, VTINX)
and FRED (`DTB3`, `CPIAUCSL`). No API key required; nothing is checked
into the repo, everything is downloaded at run time.

*Backtested results are not a reliable indicator of future results. This is
a student project for 2270 Financial Modeling (Group_BI), not investment
advice.*
