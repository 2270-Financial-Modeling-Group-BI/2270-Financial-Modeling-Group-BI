"""Volatility-Managed Dividend Income Strategy — Streamlit app.

2270 Financial Modeling, Group_BI. All calculations are in strategy.py and
are a direct port of the backtest engine in
`../Volatility_Managed_Dividend_Strategy_v2.ipynb`, so this app's numbers
match the notebook's for the same parameters.

Run locally:  pip install -r app/requirements.txt  &&  streamlit run app/app.py
"""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import streamlit as st

import strategy as sg

st.set_page_config(page_title="Volatility-Managed Dividend Income Strategy", layout="wide")

GREEN, GOLD, GREY, PURPLE = "#123B3A", "#B5893C", "#8C939B", "#7A5C99"
INK, MUTED, PAPER = "#1E2A32", "#5E6A73", "#FAF8F4"
OK, WARN = "#2E6B4F", "#A4461E"
NAMES = {"Strategy": "Dividend sleeve + volatility targeting", "Fixed mix": "Same sleeve, fixed 30/70",
         "Benchmark": "Benchmark 30/70 SPY/SHV", "VTINX": "Vanguard retirement fund (VTINX)",
         "S&P 500": "Stock market (S&P 500)"}
COLORS = {"Strategy": GREEN, "Fixed mix": GOLD, "Benchmark": GREY, "VTINX": PURPLE, "S&P 500": "#B0391F"}
CRISES = [("Financial\ncrisis", "2008-09-01", "2009-03-31", "left"), ("COVID-19 ", "2020-02-01", "2020-04-30", "right"),
          ("Inflation\nshock", "2022-01-01", "2022-10-31", "left")]

st.markdown(f"""
<style>
.block-container {{ max-width: 1120px; padding-top: 2.6rem; padding-bottom: 3rem; }}
h1, h2, h3 {{ font-family: Georgia, 'Times New Roman', serif !important; color: {GREEN} !important; font-weight: 600 !important; }}
h1 {{ font-size: 2.3rem !important; margin-bottom: .2rem; }}
.overline {{ font-size: .78rem; letter-spacing: .12em; text-transform: uppercase; color: {MUTED}; margin-bottom: .2rem; }}
.card {{ background: #FFFFFF; border: 1px solid #E4DED3; border-radius: 12px; padding: 1.1rem 1.3rem 1.2rem; min-height: 11rem; }}
.card .label {{ font-size: .78rem; letter-spacing: .08em; text-transform: uppercase; color: {MUTED}; }}
.card .value {{ font-family: Georgia, serif; font-size: 2.3rem; color: {GREEN}; line-height: 1.15; margin: .35rem 0 .25rem; }}
.card .note {{ font-size: .9rem; color: {INK}; line-height: 1.4; }}
.verdict {{ margin-top: .5rem; font-size: .9rem; font-weight: 600; }}
.ok {{ color: {OK}; }} .warn {{ color: {WARN}; }}
.small {{ font-size: .82rem; color: {MUTED}; line-height: 1.5; }}
</style>
""", unsafe_allow_html=True)


# ------------------------------------------------------------------ calculations (cached)
@st.cache_data(ttl=24 * 3600, show_spinner="Downloading market data from Yahoo Finance and FRED (~500 tickers, first run only) ...")
def load_raw():
    return sg.download_data()


@st.cache_data(show_spinner="Building the dividend-stock universe and sleeve history ...")
def load_universe(_raw):
    return sg.prepare(_raw)


@st.cache_data(show_spinner=False)
def run(_d, target_vol, window, min_eq, max_eq, band, tc_bps):
    tc_rate = tc_bps / 10_000
    res_main = sg.backtest(_d, "div", "voltarget", target_vol=target_vol, window=window,
                           min_eq=min_eq, max_eq=max_eq, band=band, tc_rate=tc_rate)
    res_fixed = sg.backtest(_d, "div", "fixed", equity_share=sg.FIXED_SHARE, tc_rate=tc_rate)
    bench = sg.fixed_mix(_d, {sg.EQ_BM: 0.30, sg.BOND: 0.70})
    vtinx = sg.bench_ret(_d, sg.PEER)
    spy = sg.bench_ret(_d, sg.EQ_BM)
    port = pd.DataFrame({"Strategy": res_main["ret"], "Fixed mix": res_fixed["ret"],
                         "Benchmark": bench, "VTINX": vtinx, "S&P 500": spy})
    return res_main, res_fixed, port


@st.cache_data(show_spinner="Simulating thousands of retirements ...")
def monte_carlo(_port, infl_pa, wd_rate, n_sim):
    out = {}
    for name in _port:
        m = sg.simulate_retirement(sg.monthly(_port[name]), infl_pa, method="block", wr=wd_rate, n=n_sim)
        out[name] = {k: v for k, v in m.items() if not k.startswith("_")}
    return out


def usd(x):
    return f"${x:,.0f}"


def card(label, value, note, verdict=None, good=True):
    v = f'<div class="verdict {"ok" if good else "warn"}">{verdict}</div>' if verdict else ""
    return f'<div class="card"><div class="label">{label}</div><div class="value">{value}</div><div class="note">{note}</div>{v}</div>'


def style_axes(ax):
    ax.set_facecolor(PAPER)
    for s in ["top", "right"]:
        ax.spines[s].set_visible(False)
    ax.tick_params(colors=INK, labelsize=11, length=0)
    ax.grid(axis="y", color="#ECEFF1", lw=0.8)


def shade_crises(ax, top):
    for label, a, b, ha in CRISES:
        ax.axvspan(pd.Timestamp(a), pd.Timestamp(b), color="#F3EEE4", zorder=0, lw=0)
        ax.text(pd.Timestamp(a) if ha == "right" else pd.Timestamp(a) + pd.Timedelta(days=40), top, label,
                fontsize=9.5, color=MUTED, va="top", ha=ha)


# ------------------------------------------------------------------ header
st.markdown('<div class="overline">Interactive app &middot; Group_BI &middot; 2270 Financial Modeling</div>',
           unsafe_allow_html=True)
st.title("Volatility-Managed Dividend Income Strategy")
st.markdown(
    '<p class="small" style="font-size:1.0rem; color:#1E2A32; max-width: 46rem;">'
    "2270 Financial Modeling &middot; Group_BI. A dividend-stock sleeve (S&amp;P 500 stocks yielding "
    "&ge;3%, re-selected quarterly) paired with short-term US Treasuries. Each month the equity share is "
    "set by a volatility target instead of a fixed split: calm markets &rarr; more equity, turbulent "
    "markets &rarr; less. The calculations below are the same engine as the backtest notebook "
    "(<code>strategy.py</code>), so changing a setting here reproduces exactly what that setting would "
    "give in the notebook.</p>", unsafe_allow_html=True)

with st.sidebar:
    st.header("Strategy parameters")
    target_vol = st.slider("Target volatility (σ*)", 2, 15, int(sg.TARGET_VOL * 100), help="% per year") / 100
    window = st.selectbox("Volatility window (trading days)", [20, 40, 60, 90, 120, 180],
                          index=[20, 40, 60, 90, 120, 180].index(sg.VOL_WINDOW))
    min_eq, max_eq = st.slider("Equity share bounds (%)", 0, 100,
                               (int(sg.MIN_EQ * 100), int(sg.MAX_EQ * 100)))
    min_eq, max_eq = min_eq / 100, max_eq / 100
    band = st.slider("No-trade band (±pp)", 0, 15, int(sg.BAND * 100)) / 100
    tc_bps = st.slider("Transaction cost (bps)", 0, 50, int(sg.TC_RATE * 10_000))
    st.divider()
    st.header("Retirement plan")
    wd_rate = st.slider("Yearly withdrawal rate", 2.0, 6.0, sg.MC_WITHDRAWAL * 100, 0.25) / 100
    n_sim = st.select_slider("Simulated retirements", options=[500, 1_000, 2_000, 5_000, 10_000], value=2_000)

try:
    raw = load_raw()
    d = load_universe(raw)
    res_main, res_fixed, port = run(d, target_vol, window, min_eq, max_eq, band, tc_bps)
except Exception as exc:
    st.error(f"The market data could not be loaded ({exc}). Yahoo Finance sometimes rate-limits requests: "
             "please reload the page in a minute.")
    st.stop()

perf = sg.perf_table(port, d["rf"])
rel = {c: sg.relative_row(port[c], port["Benchmark"], d["rf"]) for c in port if c != "Benchmark"}
mc = monte_carlo(port, d["infl_pa"], wd_rate, n_sim)

# ------------------------------------------------------------------ headline numbers
st.header("Result with these settings")
lasts = 1 - mc["Strategy"]["P(ruin before 95)"]
mdd = perf.loc["Strategy", "Max drawdown"]
dd_limit = perf.loc["VTINX", "Max drawdown"]
k1, k2, k3 = st.columns(3)
k1.markdown(card("Annualized return", f"{perf.loc['Strategy', 'Ann. average return']:.2%}",
                 f"vs. {perf.loc['Benchmark', 'Ann. average return']:.2%} for the 30/70 SPY/SHV benchmark."),
           unsafe_allow_html=True)
k2.markdown(card("30-year retirement, 4%-style withdrawal", f"{lasts:.1%}",
                 f"of {n_sim:,} simulated retirements (block bootstrap) do not run out of money by age 95, "
                 f"withdrawing {wd_rate:.2%} a year from ${sg.MC_START_WEALTH:,.0f}.",
                 f"Meets the {1 - sg.RUIN_LIMIT:.0%} standard" if lasts >= 1 - sg.RUIN_LIMIT
                 else f"Below the {1 - sg.RUIN_LIMIT:.0%} standard",
                 lasts >= 1 - sg.RUIN_LIMIT), unsafe_allow_html=True)
k3.markdown(card("Maximum drawdown", f"{mdd:.1%}",
                 f"vs. {dd_limit:.1%} for VTINX, the retiree-fund reference point.",
                 "Within the VTINX reference" if mdd >= dd_limit else "Worse than VTINX",
                 mdd >= dd_limit), unsafe_allow_html=True)

# ------------------------------------------------------------------ cumulative performance
st.header("Cumulative performance")
L = np.log(1 + port)
cum = L.cumsum().apply(np.exp)
fig, ax = plt.subplots(figsize=(10, 4.3), facecolor=PAPER)
for name in ["S&P 500", "VTINX", "Benchmark", "Fixed mix", "Strategy"]:
    ax.plot(cum.index, cum[name], color=COLORS[name], lw=2.6 if name == "Strategy" else 1.4,
           label=f"{NAMES.get(name, name)}  ({cum[name].iloc[-1]:.2f})")
style_axes(ax)
shade_crises(ax, cum.values.max() * 1.03)
ax.set_title("Growth of $1 invested, total return, net of trading costs", loc="left", fontsize=12, color=INK)
ax.legend(frameon=False, fontsize=9.5, loc="upper left")
fig.tight_layout()
st.pyplot(fig)

# ------------------------------------------------------------------ performance table
st.header("Performance measures")
st.dataframe(perf.style.format({
    "Ann. average return": "{:.2%}", "CAGR": "{:.2%}", "Ann. volatility": "{:.2%}",
    "Sharpe ratio": "{:.2f}", "Max drawdown": "{:.2%}", "SRRI class (approx.)": "{:.0f}",
}), use_container_width=True)

st.subheader("Alpha, beta and information ratio vs. the benchmark (30/70 SPY/SHV)")
rel_df = pd.DataFrame(rel).T
st.dataframe(rel_df.style.format({
    "Alpha (ann.)": "{:.2%}", "t-stat alpha": "{:.2f}", "Beta": "{:.2f}", "Residual vol (ann.)": "{:.2%}",
    "IR (alpha / resid. vol)": "{:.2f}", "Active return (ann.)": "{:.2%}", "Tracking error (ann.)": "{:.2%}",
    "IR (active / TE)": "{:.2f}",
}), use_container_width=True)
st.markdown('<p class="small">Beta is not annualized. Alpha, active return and tracking error are annualized '
            "(×252). All measures use daily simple returns net of trading costs.</p>", unsafe_allow_html=True)

# ------------------------------------------------------------------ how it works
st.header("How the rule allocates")
left, right = st.columns([2, 3])
with left:
    st.markdown(f"""
- **Universe:** S&P 500 stocks with a trailing-12-month dividend yield between {sg.YIELD_MIN:.0%} and
  {sg.YIELD_MAX:.0%}, weighted by yield (capped at {sg.MAX_STOCK_WEIGHT:.0%} per stock), re-selected every
  quarter using only information available on that date — {d['n_stocks']} stocks pass the filter at least
  once over the sample.
- **Asset mix:** at month-end, equity share = clip(target vol ÷ estimated sleeve volatility,
  {min_eq:.0%}, {max_eq:.0%}), estimated over the last {window} trading days.
- **Rebalancing:** trades only when the actual equity share drifts more than ±{band:.0%} from target, to
  limit turnover and cost ({tc_bps} bps per dollar traded).
- **No forecasts:** the rule only looks at trailing dividend yield and trailing volatility; it never
  predicts returns.
""")
with right:
    fig2, ax2 = plt.subplots(figsize=(6, 3.8), facecolor=PAPER)
    ax2.fill_between(res_main["eq_share"].index, 0, res_main["eq_share"].values, color=GREEN, alpha=0.9,
                     step="pre", lw=0)
    ax2.axhline(max_eq, color=GOLD, ls=(0, (4, 3)), lw=1.2)
    ax2.text(res_main["eq_share"].index[-1], max_eq + 0.02, f"cap {max_eq:.0%}", color=GOLD, fontsize=10, ha="right")
    style_axes(ax2)
    shade_crises(ax2, 0.97)
    ax2.set_ylim(0, 1)
    ax2.yaxis.set_major_formatter(mtick.PercentFormatter(1.0, decimals=0))
    ax2.set_title("Equity share over time", loc="left", fontsize=12, color=INK)
    fig2.tight_layout()
    st.pyplot(fig2)

# ------------------------------------------------------------------ retirement simulation detail
with st.expander("Retirement simulation detail (all portfolios)"):
    mc_df = pd.DataFrame(mc).T
    st.dataframe(mc_df.style.format({
        "P(ruin before 95)": "{:.1%}", "Median final wealth (real, today's USD)": "${:,.0f}",
        "5th pct final wealth (real)": "${:,.0f}", "Median age at ruin (if ruined)": "{:.1f}",
    }), use_container_width=True)
    st.markdown(f'<p class="small">Each portfolio\'s own monthly returns are resampled with a '
                f"{sg.MC_BLOCK}-month block bootstrap ({n_sim:,} draws of a {sg.MC_YEARS}-year retirement "
                f"starting at ${sg.MC_START_WEALTH:,.0f}), which preserves volatility clustering. Withdrawals "
                f"are {wd_rate:.2%} of starting wealth per year, indexed to CPI inflation "
                f"({d['infl_pa']:.2%} p.a. over the sample).</p>", unsafe_allow_html=True)

st.markdown(f"""<p class="small" style="margin-top:2rem">Backtest {d['dates'][0]:%B %Y} – {d['dates'][-1]:%B %Y},
daily. Data: Yahoo Finance via <code>yfinance</code> (S&amp;P 500 constituents, SHV, SPY, VYM, VTINX) and FRED
(DTB3, CPIAUCSL). Past performance does not guarantee future results; the simulations are estimates, not
forecasts. This is a student project for 2270 Financial Modeling (Group_BI), not investment advice. Notebook and
source code: see this repository's <code>main</code> branch for the backtest notebook and <code>app/</code> for
this app.</p>""", unsafe_allow_html=True)
