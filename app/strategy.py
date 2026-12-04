"""Steady Income Strategy (Group_BI) — calculations for the Streamlit app.

This module is a direct port of the backtest engine in our notebook
(`Volatility_Managed_Dividend_Strategy_v2.ipynb`): the same investable
universe, the same dividend-sleeve selection rule, the same volatility
targeting rule, the same backtest engine, the same performance measures,
and the same Monte Carlo retirement simulation. With the notebook's base
parameters, this module reproduces the notebook's numbers; the app only
lets the user vary a few parameters (target volatility, volatility window,
the rebalancing band, trading cost, and the retirement withdrawal rate)
around that same engine, as the assignment's optional-app brief asks.

Nothing here invents a different strategy. Where this file departs from
the notebook it is only to make the heavy parts (universe download and
construction) cacheable separately from the cheap parts (the backtest
itself), so the Streamlit app can recompute a changed parameter in under a
second instead of re-downloading ~480 tickers on every slider move.
"""
import time

import numpy as np
import pandas as pd

# --- sample period --------------------------------------------------------
DATA_START = "2007-01-01"   # one extra year: first trailing-12m yield and first volatility estimate
BT_START   = "2008-01-01"   # first backtest day (includes the 2008 financial crisis)
BT_END     = "2024-12-31"   # last backtest day
YF_END     = "2025-01-01"   # yfinance 'end' is exclusive
SPLIT_DATE = "2015-12-31"   # sub-periods: zero-rate era (Fed's first hike Dec 2015) vs. after

# --- equity sleeve ---------------------------------------------------------
YIELD_MIN        = 0.03     # minimum trailing-12m dividend yield
YIELD_MAX        = 0.15     # above 15% treated as data error / distressed "yield trap"
MAX_STOCK_WEIGHT = 0.05     # max weight of a single stock inside the sleeve
MIN_HISTORY_DAYS = 252      # one year of price history before a stock can be selected

# --- asset mix (base case) -------------------------------------------------
TARGET_VOL   = 0.06         # volatility target of the total portfolio (p.a.)
VOL_WINDOW   = 60           # trading days used to estimate equity-sleeve volatility
MIN_EQ       = 0.10         # equity share bounds for volatility targeting
MAX_EQ       = 0.50
FIXED_SHARE  = 0.30         # comparison rule: fixed 30/70
BAND         = 0.05         # trade the mix only if |actual - target equity share| > 5 pp
TC_RATE      = 0.001        # 10 bp per dollar traded (buys AND sells)

# --- assets & benchmarks ----------------------------------------------------
BOND   = "SHV"              # iShares Short Treasury Bond ETF (T-bills 1-12m)
EQ_BM  = "SPY"               # S&P 500 ETF
DIV_BM = "VYM"               # Vanguard High Dividend Yield ETF (survivorship-free dividend control)
PEER   = "VTINX"             # Vanguard Target Retirement Income Fund (real retiree product)

# --- Monte Carlo (USD) -------------------------------------------------------
MC_SIMS, MC_YEARS = 10_000, 30          # retirement from 65 to 95
MC_START_WEALTH   = 500_000             # USD
MC_WITHDRAWAL     = 0.04                # initial withdrawal rate, then inflation-indexed
RUIN_LIMIT        = 0.10                # decision rule: P(ruin before 95) must stay below 10%
SEED              = 2270
MC_BLOCK          = 6                   # block length in months for the block bootstrap

# Investable universe: S&P 500 constituents (list as of 2025, Yahoo notation).
# NOTE: today's constituents -> survivorship bias, discussed in the notebook.
SP500 = ['A','AAPL','ABBV','ABNB','ABT','ACGL','ACN','ADBE','ADI','ADM','ADP','ADSK','AEE','AEP','AES','AFL','AIG','AIZ','AJG','AKAM','ALB','ALGN','ALL','ALLE','AMAT','AMCR','AMD','AME','AMGN','AMP','AMT','AMZN','ANET','AON','AOS','APA','APD','APH','APO','APTV','ARE','ATO','AVB','AVGO','AVY','AWK','AXON','AXP','AZO','BA','BAC','BALL','BAX','BBY','BDX','BEN','BF-B','BG','BIIB','BK','BKNG','BKR','BLDR','BLK','BMY','BR','BRK-B','BRO','BSX','BX','BXP','C','CAG','CAH','CARR','CAT','CB','CBOE','CBRE','CCI','CCL','CDNS','CDW','CEG','CF','CFG','CHD','CHRW','CHTR','CI','CINF','CL','CLX','CMCSA','CME','CMG','CMI','CMS','CNC','CNP','COF','COIN','COO','COP','COR','COST','CPAY','CPB','CPRT','CPT','CRL','CRM','CRWD','CSCO','CSGP','CSX','CTAS','CTRA','CTSH','CTVA','CVS','CVX','CZR','D','DAL','DASH','DAY','DD','DDOG','DE','DECK','DELL','DG','DGX','DHI','DHR','DIS','DLR','DLTR','DOC','DOV','DOW','DPZ','DRI','DTE','DUK','DVA','DVN','DXCM','EA','EBAY','ECL','ED','EFX','EG','EIX','EL','ELV','EMN','EMR','ENPH','EOG','EPAM','EQIX','EQR','EQT','ERIE','ES','ESS','ETN','ETR','EVRG','EW','EXC','EXE','EXPD','EXPE','EXR','F','FANG','FAST','FCX','FDS','FDX','FE','FFIV','FI','FICO','FIS','FITB','FOX','FOXA','FRT','FSLR','FTNT','FTV','GD','GDDY','GE','GEHC','GEN','GEV','GILD','GIS','GL','GLW','GM','GNRC','GOOG','GOOGL','GPC','GPN','GRMN','GS','GWW','HAL','HAS','HBAN','HCA','HD','HIG','HII','HLT','HOLX','HON','HPE','HPQ','HRL','HSIC','HST','HSY','HUBB','HUM','HWM','IBM','ICE','IDXX','IEX','IFF','INCY','INTC','INTU','INVH','IP','IPG','IQV','IR','IRM','ISRG','IT','ITW','IVZ','J','JBHT','JBL','JCI','JKHY','JNJ','JPM','K','KDP','KEY','KEYS','KHC','KIM','KKR','KLAC','KMB','KMI','KMX','KO','KR','KVUE','L','LDOS','LEN','LH','LHX','LII','LIN','LKQ','LLY','LMT','LNT','LOW','LRCX','LULU','LUV','LVS','LW','LYB','LYV','MA','MAA','MAR','MAS','MCD','MCHP','MCK','MCO','MDLZ','MDT','MET','META','MGM','MHK','MKC','MKTX','MLM','MMC','MMM','MNST','MO','MOH','MOS','MPC','MPWR','MRK','MRNA','MS','MSCI','MSFT','MSI','MTB','MTCH','MTD','MU','NCLH','NDAQ','NDSN','NEE','NEM','NFLX','NI','NKE','NOC','NOW','NRG','NSC','NTAP','NTRS','NUE','NVDA','NVR','NWS','NWSA','NXPI','O','ODFL','OKE','OMC','ON','ORCL','ORLY','OTIS','OXY','PANW','PAYC','PAYX','PCAR','PCG','PEG','PEP','PFE','PFG','PG','PGR','PH','PHM','PKG','PLD','PLTR','PM','PNC','PNR','PNW','PODD','POOL','PPG','PPL','PRU','PSA','PSKY','PSX','PTC','PWR','PYPL','QCOM','RCL','REG','REGN','RF','RJF','RL','RMD','ROK','ROL','ROP','ROST','RSG','RTX','RVTY','SBAC','SBUX','SCHW','SHW','SJM','SLB','SMCI','SNA','SNPS','SO','SOLV','SPG','SPGI','SRE','STE','STLD','STT','STX','STZ','SW','SWK','SWKS','SYF','SYK','SYY','T','TAP','TDG','TDY','TECH','TEL','TER','TFC','TGT','TJX','TKO','TMO','TMUS','TPL','TPR','TRGP','TRMB','TROW','TRV','TSCO','TSLA','TSN','TT','TTD','TTWO','TXN','TXT','TYL','UAL','UBER','UDR','UHS','ULTA','UNH','UNP','UPS','URI','USB','V','VICI','VLO','VLTO','VMC','VRSK','VRSN','VRTX','VST','VTR','VTRS','VZ','WAB','WAT','WBD','WDAY','WDC','WEC','WELL','WFC','WM','WMB','WMT','WRB','WSM','WST','WTW','WY','WYNN','XEL','XOM','XYL','XYZ','YUM','ZBH','ZBRA','ZTS']

# Tickers that changed after the list was compiled (verified via company press releases)
TICKER_CHANGES = {"BK": "BNY",     # Bank of New York Mellon: BK -> BNY (21 May 2026)
                  "EQR": "VMRK"}   # Equity Residential merged with AvalonBay into Vivmark Residential (2026)
SP500 = [TICKER_CHANGES.get(t, t) for t in SP500]


# --- data (notebook: data download and checks) -----------------------------
def download_yahoo(tickers, start, end, chunk=100, pause=2.0):
    """Daily prices + dividends; returns dict of DataFrames (date x ticker)."""
    import yfinance as yf
    fields = {"Adj Close": [], "Close": [], "Dividends": []}
    for i in range(0, len(tickers), chunk):
        raw = yf.download(tickers[i:i + chunk], start=start, end=end, interval="1d",
                          auto_adjust=False, actions=True, progress=False, threads=True)
        lvl0 = raw.columns.get_level_values(0)
        for f in fields:
            if f in lvl0:
                fields[f].append(raw[f])
        time.sleep(pause)
    out = {f: pd.concat(v, axis=1) for f, v in fields.items() if len(v) > 0}
    for f in out:
        out[f] = out[f].loc[:, ~out[f].columns.duplicated()]
        if out[f].index.tz is not None:
            out[f].index = out[f].index.tz_localize(None)
    return out


def empty_tickers(d, tickers):
    return [t for t in tickers if t not in d["Adj Close"].columns or d["Adj Close"][t].isna().all()]


def fred(series_id, start=DATA_START, end=BT_END):
    """FRED series via the public CSV endpoint. No API key required."""
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}&cosd={start}&coed={end}"
    s = pd.read_csv(url, index_col=0, parse_dates=True, na_values=".").iloc[:, 0]
    return pd.to_numeric(s, errors="coerce").dropna()


def download_data():
    """Everything the engine needs: prices, dividends, risk-free rate, CPI.
    Wrap this call in st.cache_data in the app — it is the slow, network-bound step."""
    all_tickers = SP500 + [BOND, EQ_BM, DIV_BM, PEER]
    data = download_yahoo(all_tickers, DATA_START, YF_END)
    missing = empty_tickers(data, all_tickers)
    if missing:
        retry = download_yahoo(missing, DATA_START, YF_END, chunk=50, pause=5.0)
        for f in data:
            if f in retry:
                keep = [c for c in data[f].columns if c not in retry[f].columns]
                data[f] = pd.concat([data[f][keep], retry[f]], axis=1)

    adj = data["Adj Close"].sort_index()
    close = data["Close"].sort_index()
    divs = data.get("Dividends", pd.DataFrame(0.0, index=adj.index, columns=adj.columns)).sort_index()
    divs = divs.reindex(index=adj.index, columns=adj.columns).fillna(0.0)

    for t in [BOND, EQ_BM, DIV_BM, PEER]:
        if t not in adj.columns or not adj[t].notna().any():
            raise RuntimeError(f"{t} could not be downloaded from Yahoo Finance - please retry")

    tbill = fred("DTB3") / 100
    cpi = fred("CPIAUCSL")
    return dict(adj=adj, close=close, divs=divs, tbill=tbill, cpi=cpi)


# --- universe and sleeve construction (notebook Sections 3-4) ---------------
def cap_weights(w, cap):
    """Cap single weights at 'cap', redistribute the excess pro rata."""
    w = w.copy()
    if len(w) == 0:
        return w
    cap = max(cap, 1.0 / len(w))
    for _ in range(100):
        over = w > cap + 1e-12
        if not over.any():
            break
        excess = (w[over] - cap).sum()
        w[over] = cap
        under = w < cap - 1e-12
        w[under] += excess * w[under] / w[under].sum()
    return w


def prepare(raw):
    """Build the investable universe, dividend-sleeve weights at each
    reconstitution date, and the matrices the backtest engine needs.
    Depends only on the downloaded data, not on strategy parameters, so it
    can be cached independently of the (cheap, fast) backtest itself."""
    adj, close, divs = raw["adj"], raw["close"], raw["divs"]
    dates = adj.loc[BT_START:BT_END].index

    rets = adj / adj.shift(1) - 1
    trail_div = divs[[t for t in SP500 if t in divs.columns]].rolling("365D").sum()
    stocks_present = [t for t in SP500 if t in adj.columns and adj[t].notna().any()]
    yield_ttm = trail_div[stocks_present] / close[stocks_present]
    history = close[stocks_present].notna().cumsum()

    _d = pd.Series(dates, index=dates)
    month_ends = pd.DatetimeIndex(_d.groupby([dates.year, dates.month]).max().values)
    quarter_ends = month_ends[month_ends.month.isin([3, 6, 9, 12])]
    recon_dates = pd.DatetimeIndex([dates[0]]).union(quarter_ends[quarter_ends > dates[0]])
    month_end_set, recon_set = set(month_ends), set(recon_dates)

    def select_sleeve(date):
        yt = yield_ttm.loc[date]
        ok = ((yt >= YIELD_MIN) & (yt <= YIELD_MAX) & (history.loc[date] >= MIN_HISTORY_DAYS)
              & close.loc[date, stocks_present].notna())
        yt = yt[ok]
        if len(yt) == 0:
            return pd.Series(dtype=float)
        return cap_weights(yt / yt.sum(), MAX_STOCK_WEIGHT)

    sleeves = {d: select_sleeve(d) for d in recon_dates}

    off = adj.index.get_loc(dates[0])
    cols_div = stocks_present + [BOND]
    univ = {
        "div": {"R": rets.loc[dates, cols_div].fillna(0.0).to_numpy(),
                "Rfull": rets[stocks_present].fillna(0.0).to_numpy(),
                "sleeves": {d: w.reindex(stocks_present).fillna(0.0).to_numpy() for d, w in sleeves.items()}},
        "spy": {"R": rets.loc[dates, [EQ_BM, BOND]].fillna(0.0).to_numpy(),
                "Rfull": rets[[EQ_BM]].fillna(0.0).to_numpy(),
                "sleeves": {d: np.array([1.0]) for d in recon_dates}},
    }

    tbill, cpi = raw["tbill"], raw["cpi"]
    rf = (1 + tbill.reindex(tbill.index.union(dates)).ffill().reindex(dates)) ** (1 / 252) - 1
    rf.name = "rf"
    cpi_bt = cpi.loc[BT_START:BT_END]
    infl_pa = (cpi_bt.iloc[-1] / cpi_bt.iloc[0]) ** (12 / (len(cpi_bt) - 1)) - 1

    return dict(dates=dates, rets=rets, univ=univ, recon_dates=recon_dates, recon_set=recon_set,
                month_end_set=month_end_set, off=off, rf=rf, infl_pa=infl_pa,
                n_stocks=len(stocks_present), stocks_present=stocks_present)


# --- backtest engine (notebook Section 4) -----------------------------------
def backtest(d, universe="div", mode="voltarget", equity_share=FIXED_SHARE, target_vol=TARGET_VOL,
             window=VOL_WINDOW, min_eq=MIN_EQ, max_eq=MAX_EQ, band=BAND, tc_rate=TC_RATE):
    """Same engine as the notebook: one rule, applied at reconstitution and
    month-end dates, with a no-trade band and proportional trading costs."""
    dates, off = d["dates"], d["off"]
    U = d["univ"][universe]
    R, Rfull = U["R"], U["Rfull"]
    recon_set, month_end_set = d["recon_set"], d["month_end_set"]
    T, N = R.shape
    vals = np.zeros(N)
    nav, cost, traded = np.zeros(T), np.zeros(T), np.zeros(T)
    eq_share, eq_target, vol_est = np.full(T, np.nan), np.full(T, np.nan), np.full(T, np.nan)
    sleeve, tgt = None, np.nan
    for t in range(T):
        if t > 0:
            vals = vals * (1 + R[t])
        total = vals.sum() if t > 0 else 1.0
        dt = dates[t]
        is_recon, is_me = dt in recon_set, dt in month_end_set
        if is_recon:
            sleeve = U["sleeves"][dt]
        if t == 0 or is_recon or is_me:
            eq_now = vals[:-1].sum()
            if sleeve.sum() == 0:
                tgt = 0.0
            elif mode == "fixed":
                tgt = equity_share
            else:
                w = sleeve if (is_recon or eq_now <= 0) else vals[:-1] / eq_now
                hist = Rfull[off + t - window + 1: off + t + 1] @ w
                vol_est[t] = hist.std(ddof=1) * np.sqrt(252)
                tgt = float(np.clip(target_vol / vol_est[t], min_eq, max_eq))
            share_now = eq_now / total if t > 0 else np.nan
            out_of_band = (t == 0) or abs(share_now - tgt) > band
            new = None
            if is_recon or t == 0:
                eq_val = tgt * total if out_of_band else eq_now
                new = np.append(eq_val * sleeve, total - eq_val)
            elif out_of_band and eq_now > 0:
                eq_val = tgt * total
                new = np.append(vals[:-1] * eq_val / eq_now, total - eq_val)
            if new is not None:
                old = vals if t > 0 else np.zeros(N)
                traded[t] = np.abs(new - old).sum()
                cost[t] = tc_rate * traded[t]
                vals = new * (total - cost[t]) / total
        nav[t] = vals.sum()
        eq_share[t], eq_target[t] = vals[:-1].sum() / nav[t], tgt
    idx = dates
    return {"ret": pd.Series(nav / np.append(1.0, nav[:-1]) - 1, index=idx), "nav": pd.Series(nav, index=idx),
            "cost": pd.Series(cost, index=idx), "traded": pd.Series(traded, index=idx),
            "eq_share": pd.Series(eq_share, index=idx), "eq_target": pd.Series(eq_target, index=idx),
            "vol_est": pd.Series(vol_est, index=idx)}


def fixed_mix(d, weights, rebal=None):
    """Passive benchmark: fixed weights, rebalanced at month-ends, no costs."""
    dates = d["dates"]
    rebal = d["month_end_set"] if rebal is None else rebal
    names = list(weights)
    w = np.array([weights[n] for n in names])
    Rm = d["rets"].loc[dates, names].fillna(0.0).to_numpy()
    vals = w.copy()
    out = np.zeros(len(dates))
    for t in range(len(dates)):
        if t > 0:
            prev = vals.sum()
            vals = vals * (1 + Rm[t])
            out[t] = vals.sum() / prev - 1
        if dates[t] in rebal:
            vals = w * vals.sum()
    return pd.Series(out, index=dates)


def bench_ret(d, ticker):
    dates = d["dates"]
    r = d["rets"].loc[dates, ticker].fillna(0.0).copy()
    r.iloc[0] = 0.0
    return r


# --- performance measures (notebook Section 6), daily simple returns -------
def max_drawdown(r):
    c = (1 + r).cumprod()
    return (c / c.cummax() - 1).min()


def regress(r, rb, rf):
    """OLS (r-rf) = a + b (rb-rf) + e ; returns daily a, b, residuals, t-stat(a)."""
    y = (r - rf).to_numpy()
    x = (rb - rf).to_numpy()
    X = np.column_stack([np.ones_like(x), x])
    coef, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ coef
    s2 = e @ e / (len(y) - 2)
    se = np.sqrt(np.diag(s2 * np.linalg.inv(X.T @ X)))
    return coef[0], coef[1], e, coef[0] / se[0] if se[0] > 0 else np.nan


def srri_class(vol):
    """UCITS SRRI volatility buckets (CESR/10-673); approximation on full-sample vol."""
    return int(np.searchsorted([0.005, 0.02, 0.05, 0.10, 0.15, 0.25], vol, side="right") + 1)


def perf_table(df, rf):
    rows = {}
    for c in df:
        r = df[c]
        ex = r - rf.loc[r.index]
        yrs = len(r) / 252
        rows[c] = {"Ann. average return": r.mean() * 252,
                   "CAGR": (1 + r).prod() ** (1 / yrs) - 1,
                   "Ann. volatility": r.std() * np.sqrt(252),
                   "Sharpe ratio": ex.mean() * 252 / (ex.std() * np.sqrt(252)),
                   "Max drawdown": max_drawdown(r),
                   "SRRI class (approx.)": srri_class(r.std() * np.sqrt(252))}
    return pd.DataFrame(rows).T


def relative_row(r, rb, rf):
    a, b, e, t_a = regress(r, rb, rf.loc[r.index])
    active = r - rb
    te = active.std() * np.sqrt(252)
    rv = e.std() * np.sqrt(252)
    return {"Alpha (ann.)": a * 252, "t-stat alpha": t_a, "Beta": b, "Residual vol (ann.)": rv,
            "IR (alpha / resid. vol)": a * 252 / rv if rv > 0 else np.nan,
            "Active return (ann.)": active.mean() * 252, "Tracking error (ann.)": te,
            "IR (active / TE)": active.mean() * 252 / te if te > 0 else np.nan}


# --- Monte Carlo retirement simulation (notebook Section 7) ----------------
def monthly(r):
    return ((1 + r).groupby([r.index.year, r.index.month]).prod() - 1).to_numpy()


def simulate_retirement(m_rets, infl_pa, method="block", wr=MC_WITHDRAWAL, n=MC_SIMS, years=MC_YEARS,
                        w0=MC_START_WEALTH, seed=SEED, block=MC_BLOCK):
    rng = np.random.default_rng(seed)
    M = years * 12
    if method == "normal":
        draws = rng.normal(m_rets.mean(), m_rets.std(), (n, M))
    elif method == "bootstrap":
        draws = rng.choice(m_rets, size=(n, M), replace=True)
    else:  # "block": keeps volatility clustering
        nb = int(np.ceil(M / block))
        starts = rng.integers(0, len(m_rets) - block + 1, size=(n, nb))
        idx = (starts[:, :, None] + np.arange(block)).reshape(n, nb * block)[:, :M]
        draws = m_rets[idx]
    wd = w0 * wr / 12 * (1 + infl_pa) ** (np.arange(M) // 12)
    W = np.full(n, float(w0))
    paths = np.zeros((n, M))
    ruin = np.full(n, np.nan)
    for m in range(M):
        W = (W - wd[m]) * (1 + draws[:, m])
        ruin[(W <= 0) & np.isnan(ruin)] = m
        W = np.maximum(W, 0.0)
        paths[:, m] = W
    real_end = W / (1 + infl_pa) ** years
    ruined = ~np.isnan(ruin)
    return {"P(ruin before 95)": ruined.mean(),
            "Median final wealth (real, today's USD)": np.median(real_end),
            "5th pct final wealth (real)": np.percentile(real_end, 5),
            "Median age at ruin (if ruined)": 65 + np.median(ruin[ruined]) / 12 if ruined.any() else np.nan,
            "_paths": paths}
