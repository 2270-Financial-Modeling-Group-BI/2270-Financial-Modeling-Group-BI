# Volatility-Managed Dividend Income Strategy for Retirees

Backtest notebook for a **2270 Financial Modeling** group assignment. It builds and tests a
dividend-income strategy for U.S. retirees that targets a constant risk budget instead of a fixed
equity/bond split, and compares it against standard benchmarks.

## Strategy in one paragraph

**Client:** U.S. retirees / near-retirees who need capital preservation and income (all figures in USD).
**Assets:** U.S. dividend stocks (S&P 500 universe) and short-term U.S. Treasuries (ETF `SHV`).
**Equity sleeve:** every quarter, select stocks whose trailing-12-month dividend yield — computed
only from data available on that date — is at least 3%; weight them by dividend yield (max 5% per stock).
**Asset mix (volatility targeting):** at every month-end the equity share is set to

```
w_t = clip( σ* / σ̂_t , 10%, 50% ),   σ* = 6%
```

where `σ̂_t` is the annualized volatility of the *currently held* equity sleeve over the past 60
trading days. Calm markets → more equity, turbulent markets → less (Moreira & Muir, 2017). Trades
happen only if the equity share deviates more than ±5pp from its target. Costs: 10bp on every
dollar bought or sold.
**Comparison:** the same dividend sleeve with a fixed 30/70 split (the original rule) is the main
internal comparison; a 30/70 SPY/SHV mix and the VYM dividend ETF serve as external benchmarks.

## What the notebook covers

| Requirement | Section |
|---|---|
| Clientele, assets, allocation rule, rebalancing | Intro, 1, 3, 4 |
| Data via API: source, sample, frequency, adjustments, missing tickers | 2 |
| Only information available at the time (point-in-time signals) | 3, 4 |
| Cumulative performance vs. benchmark | 5.2 |
| Return, volatility, Sharpe, alpha, beta, information ratio | 5.1–5.3 |
| Robustness: sub-periods, survivorship control, parameter sensitivity | 5.4, 6.2 |
| Rebalancing, turnover, transaction costs | 5.5 |
| Choice of risk level (client risk tolerance) | 6 |
| Retirement outcome with withdrawals (Monte Carlo) | 7 |
| Risks & limitations | 8 |

## Data sources

- **Yahoo Finance** (`yfinance`): daily prices and dividends for the equity universe.
- **FRED**: 3-month T-bill rate (`DTB3`) and CPI (`CPIAUCSL`), via the FRED CSV endpoint.

No API key is required and no data files are checked into the repo — everything is downloaded
at run time.

## How to run

1. Open the notebook in Google Colab or Jupyter, then **Run all**. Expect ~5–10 minutes
   (≈500 tickers of daily history).
2. If Yahoo Finance rate-limits the download, re-run the download cell.
3. Locally, install the dependencies first:

```bash
pip install -r requirements.txt
jupyter notebook Volatility_Managed_Dividend_Strategy_v2.ipynb
```

## Key assumptions

- Daily data; simple returns from adjusted close (split- and dividend-adjusted total return).
- Annualization: mean × 252, volatility × √252 (beta is **not** annualized).
- Sharpe = annualized mean excess return / annualized volatility of excess return.
- Alpha/beta from OLS of (r − rf) on (r_benchmark − rf); information ratio = annualized alpha /
  annualized residual volatility.
- Main benchmark: 30% SPY / 70% SHV (same average risk budget, no costs). Survivorship control:
  30% VYM / 70% SHV.

## Limitations (see Section 8 for full discussion)

- **Survivorship bias:** universe is today's S&P 500 list; firms that left the index since 2008
  are missing. Mitigated with the VYM benchmark.
- **Look-ahead bias:** removed for the dividend and volatility signals (tested explicitly);
  execution is still at the signal day's close, which is slightly optimistic.
- **Volatility rule:** reacts with a lag to sudden crashes and can miss sharp rebounds.
- Taxes, fund fees, and non-USD currency risk are not modelled.

## Repository contents

- `Volatility_Managed_Dividend_Strategy_v2.ipynb` — the full backtest notebook.
- `requirements.txt` — Python dependencies to run it locally.
- `app/` — interactive Streamlit app for the same strategy (see `app/README.md`).
  Deployed app: `<ADD STREAMLIT URL HERE BEFORE SUBMISSION>`.
