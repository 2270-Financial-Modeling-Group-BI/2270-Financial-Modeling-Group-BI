"""Steady Income Strategy (Group_BI) – interactive backtest.

Run locally from the repository root:  pip install -r app/requirements.txt  &&  streamlit run app/app.py
All calculations are in strategy.py and are the same as in our notebook; this file only draws the page.
"""
import html

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import streamlit as st

import strategy as sg

st.set_page_config(page_title="Steady Income Strategy · Group_BI", layout="wide",
                   initial_sidebar_state="expanded")

# ----------------------------------------------------------------------------------------------- look
INK, MUTED, RULE, PAPER = '#1E2B2A', '#6B7472', '#E4DFD5', '#FBFAF7'
GOOD, BAD = '#2F6B4F', '#A3412E'
COL = {'Strategy': '#1F4E47', 'Static mix': '#B07D3A', 'S&P 500': '#9AA1A6',
       'Short Treasuries': '#C3CBD1', 'VTINX': '#7B6A8E'}
MAX_LOSS = 0.10   # the client's loss limit (month-end values)

st.markdown("""
<style>
html, body, [class*="css"] { font-feature-settings: "tnum" 1; }
.block-container { padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1180px; }
h1, h2, h3, .serif { font-family: Georgia, "Times New Roman", serif !important; font-weight: 500 !important;
                     color: #1E2B2A; letter-spacing: -0.01em; }
.overline { font-size: 0.74rem; letter-spacing: 0.12em; text-transform: uppercase; color: #6B7472;
            margin-bottom: 0.2rem; }
.title { font-family: Georgia, serif; font-size: 2.5rem; line-height: 1.1; color: #1E2B2A; margin: 0 0 0.5rem 0; }
.lede { font-size: 1.02rem; color: #3D4847; max-width: 760px; line-height: 1.55; }
.rule-box { border-left: 3px solid #1F4E47; background: #F3F0EA; padding: 0.7rem 1rem; margin: 1rem 0 0.4rem 0;
            font-size: 0.95rem; color: #1E2B2A; border-radius: 2px; }
.rule-box code { background: transparent; color: #1F4E47; font-size: 0.95rem; padding: 0; }
.tag { display: inline-block; font-size: 0.72rem; letter-spacing: 0.04em; padding: 2px 8px; border-radius: 10px;
       margin-left: 6px; vertical-align: middle; }
.tag-base { background: #E6EFEA; color: #2F6B4F; }
.tag-mod { background: #F6E9D7; color: #8A5A1C; }
.kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 0; border-top: 1px solid #E4DFD5;
        border-bottom: 1px solid #E4DFD5; margin: 1.2rem 0 0.6rem 0; }
.kpi { padding: 0.9rem 1rem 0.8rem 0; }
.kpi + .kpi { border-left: 1px solid #E4DFD5; padding-left: 1.1rem; }
.kpi .lab { font-size: 0.78rem; color: #6B7472; }
.kpi .val { font-family: Georgia, serif; font-size: 1.9rem; color: #1E2B2A; line-height: 1.25; }
.kpi .sub { font-size: 0.8rem; color: #6B7472; }
.kpi .sub b { font-weight: 600; }
.good { color: #2F6B4F !important; } .bad { color: #A3412E !important; }
.note { font-size: 0.8rem; color: #6B7472; line-height: 1.5; margin-top: 0.3rem; }
table.tbl { border-collapse: collapse; width: 100%; font-size: 0.86rem; margin: 0.4rem 0 0.2rem 0; }
table.tbl th { text-align: right; font-weight: 600; color: #1E2B2A; padding: 6px 10px;
               border-bottom: 1.5px solid #1E2B2A; white-space: nowrap; }
table.tbl th:first-child, table.tbl td:first-child { text-align: left; color: #3D4847; }
table.tbl td { text-align: right; padding: 5px 10px; border-bottom: 1px solid #ECE8E0; white-space: nowrap; }
table.tbl td.hl, table.tbl th.hl { background: #EEF3F1; font-weight: 600; color: #1F4E47; }
.section-lead { color: #3D4847; font-size: 0.95rem; margin-bottom: 0.4rem; }
[data-testid="stSidebar"] { background: #F3F0EA; border-right: 1px solid #E4DFD5; }
[data-testid="stSidebar"] h3 { font-size: 0.78rem !important; letter-spacing: 0.12em; text-transform: uppercase;
                               font-family: inherit !important; font-weight: 600 !important; color: #6B7472;
                               margin-top: 1.2rem; }
.stTabs [data-baseweb="tab-list"] { gap: 1.6rem; border-bottom: 1px solid #E4DFD5; }
.stTabs [data-baseweb="tab"] { padding-left: 0; padding-right: 0; }
.footer { border-top: 1px solid #E4DFD5; margin-top: 2.5rem; padding-top: 0.8rem; font-size: 0.78rem; color: #6B7472; }
@media (max-width: 800px) { .kpis { grid-template-columns: repeat(2, 1fr); }
                            .kpi:nth-child(3) { border-left: none; padding-left: 0; } }
</style>
""", unsafe_allow_html=True)

plt.rcParams.update({
    'font.family': 'DejaVu Sans', 'font.size': 9, 'axes.edgecolor': '#B9B4AA', 'axes.labelcolor': MUTED,
    'xtick.color': MUTED, 'ytick.color': MUTED, 'axes.spines.top': False, 'axes.spines.right': False,
    'axes.grid': True, 'grid.color': '#ECE8E0', 'grid.linewidth': 0.8, 'axes.axisbelow': True,
    'figure.facecolor': PAPER, 'axes.facecolor': PAPER, 'savefig.facecolor': PAPER, 'figure.dpi': 150,
    'legend.frameon': False, 'legend.fontsize': 8})


def html_block(s):
    """Render HTML. Newlines are removed so that Markdown does not turn indented lines into code."""
    st.markdown(' '.join(line.strip() for line in s.splitlines()), unsafe_allow_html=True)


def table_html(df, highlight='Strategy'):
    """A plain, right-aligned table; the strategy column is shaded."""
    cols = list(df.columns)
    head = '<th></th>' + ''.join(f'<th class="{"hl" if c == highlight else ""}">{html.escape(str(c))}</th>' for c in cols)
    body = ''
    for idx, row in df.iterrows():
        cells = ''.join(f'<td class="{"hl" if c == highlight else ""}">{html.escape(str(row[c]))}</td>' for c in cols)
        body += f'<tr><td>{html.escape(str(idx))}</td>{cells}</tr>'
    return f'<table class="tbl"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>'


def kpi(label, value, sub='', cls=''):
    return (f'<div class="kpi"><div class="lab">{label}</div><div class="val {cls}">{value}</div>'
            f'<div class="sub">{sub}</div></div>')


def show(fig):
    st.pyplot(fig)
    plt.close(fig)


def pct(v, d=2):
    return '–' if pd.isna(v) else f'{v:.{d}%}'


# ----------------------------------------------------------------------------------------------- data
@st.cache_data(ttl=24 * 3600, show_spinner="Downloading prices from Yahoo Finance and data from FRED …")
def load():
    prices = sg.download_prices()
    tb3ms = sg.fred_series('TB3MS')
    cpi = sg.fred_series('CPIAUCSL')
    return prices, tb3ms, cpi


@st.cache_data(show_spinner=False)
def run(target, window, w_max, lag, cost):
    d = sg.prepare(*load())
    w = sg.target_weights(d, target, window, w_max, lag)
    bt = sg.run_backtest(d, w, cost)
    w_static = sg.static_share(d, target, w_max)
    static = sg.run_backtest(d, pd.Series(w_static, index=d['months']), cost)
    r = d['monthly_ret']
    rets = pd.DataFrame({'Strategy': bt['net'], 'Static mix': static['net'], 'S&P 500': r[sg.MKT],
                         'Short Treasuries': r[sg.BILL], 'VTINX': r[sg.PEER]})
    return d, bt, static, w_static, rets


@st.cache_data(show_spinner="Simulating retirements …")
def monte_carlo(real, rate, years, n_sim):
    idx = sg.block_indices(len(real), years, n_sim)
    R = real.values
    out = {}
    for j, name in enumerate(real.columns):
        p = sg.simulate(R[idx, j], rate)
        out[name] = {'Money lasts': np.mean(p[:, -1] > 0),
                     'Below 70% within 5 years': np.mean(p[:, :60].min(axis=1) < 0.70),
                     'Median savings at the end (start-year USD)': sg.W0 * np.median(p[:, -1])}
    return pd.DataFrame(out)


# ----------------------------------------------------------------------------------------------- sidebar
DEFAULTS = {'target': 5.0, 'window': 126, 'w_max': 60, 'older': False, 'cost': 10,
            'rate': 3.5, 'years': 30, 'n_sim': 10_000}
for k, v in DEFAULTS.items():
    if k not in st.session_state:
        st.session_state[k] = v


def reset():
    for k, v in DEFAULTS.items():
        st.session_state[k] = v


with st.sidebar:
    st.markdown('<div class="serif" style="font-size:1.25rem;margin-bottom:0.2rem;">Assumptions</div>'
                '<div class="note">Start from the settings of our prospectus and change one at a time.</div>',
                unsafe_allow_html=True)
    st.markdown('### Allocation rule')
    st.slider('Target volatility, % a year', 2.0, 10.0, step=0.5, key='target',
              help='The rule aims for this volatility. 5% follows from the client\'s 10% loss limit.')
    st.select_slider('Volatility window, trading days', options=[21, 42, 63, 126, 189, 252], key='window',
                     help='How far back the volatility of VYM is measured. 126 days ≈ six months.')
    st.slider('Maximum stock share, %', 20, 100, step=5, key='w_max',
              help='60% is the stock share of a classic 60/40 balanced fund.')
    st.toggle('Signal one month older', key='older',
              help='Robustness check: trade on the volatility of two months ago.')
    st.markdown('### Implementation')
    st.slider('Trading cost, basis points of value traded', 0, 100, step=5, key='cost')
    st.markdown('### Retirement')
    st.slider('Withdrawal, % of the start a year', 2.0, 6.0, step=0.25, key='rate',
              help='Raised with inflation every month. 3.5% is our recommendation; 4% is the rule of thumb.')
    st.select_slider('Length of retirement, years', options=[20, 25, 30, 35], key='years')
    st.select_slider('Simulated retirements', options=[1_000, 2_000, 5_000, 10_000], key='n_sim',
                     format_func=lambda v: f'{v:,}')
    st.button('Reset to prospectus settings', on_click=reset, use_container_width=True)

target = st.session_state['target'] / 100
window = st.session_state['window']
w_max = st.session_state['w_max'] / 100
lag = 2 if st.session_state['older'] else 1
cost = st.session_state['cost'] / 10_000
rate = st.session_state['rate'] / 100
years = st.session_state['years']
n_sim = st.session_state['n_sim']
is_base = all(st.session_state[k] == v for k, v in DEFAULTS.items())

# ----------------------------------------------------------------------------------------------- header
html_block(f"""
<div class="overline">Group_BI · 2270 Financial Modeling · Nova SBE</div>
<div class="title">Steady Income Strategy</div>
<div class="lede">An income portfolio for retirees who cannot afford a loss of much more than 10%. Each month a
single rule splits the savings between high-dividend US stocks (VYM) and short-term US Treasuries (SHV).
Backtest January 2008 to December 2025, monthly, after trading costs.</div>
<div class="rule-box">Stock share = <code>min({w_max:.0%}, {target:.1%} ÷ volatility of VYM over the last
{window} trading days)</code>, decided at the end of the {'previous month' if lag == 1 else 'month before last'}.
<span class="tag {'tag-base' if is_base else 'tag-mod'}">{'prospectus settings' if is_base else 'modified settings'}</span>
</div>
""")

try:
    d, bt, static, w_static, rets = run(target, window, w_max, lag, cost)
except Exception as exc:
    st.error(f'The data could not be loaded ({exc}). Yahoo Finance sometimes limits requests; '
             'please reload the page in a minute.')
    st.stop()

L = np.log(1 + rets)
rf_log = d['rf_log']
perf_static = {c: sg.performance(L[c], L['Static mix'], rf_log) for c in L}
perf_spy = {c: sg.performance(L[c], L['S&P 500'], rf_log) for c in L}
s, b = perf_static['Strategy'], perf_static['Static mix']
mdd = s['Maximum drawdown']
within = mdd <= MAX_LOSS + 1e-12
d_ret = s['Annualized average return'] - b['Annualized average return']

html_block('<div class="kpis">'
           + kpi('Average return a year', pct(s['Annualized average return']),
                 f'{d_ret:+.2%} against the static mix')
           + kpi('Volatility a year', pct(s['Annualized volatility']), f'target {target:.1%}')
           + kpi('Largest fall at a month-end', f'−{mdd:.2%}',
                 f'<b class="{"good" if within else "bad"}">{"within" if within else "above"}</b> the 10% limit',
                 '' if within else 'bad')
           + kpi('Sharpe ratio', f"{s['Sharpe ratio']:.2f}", f"static mix {b['Sharpe ratio']:.2f}")
           + '</div>')

tab1, tab2, tab3 = st.tabs(['Performance', 'Risk and stock share', 'Retirement'])

# ----------------------------------------------------------------------------------------------- performance
with tab1:
    cum = L.cumsum().apply(np.exp)
    cum.loc[pd.Timestamp(sg.PRE_SAMPLE_END)] = 1.0
    cum = cum.sort_index()

    fig, ax = plt.subplots(figsize=(10, 4.0))
    order = ['Short Treasuries', 'Static mix', 'VTINX', 'S&P 500', 'Strategy']
    for name in order:
        ax.plot(cum[name], color=COL[name], lw=2.3 if name == 'Strategy' else 1.2,
                zorder=3 if name == 'Strategy' else 2)
    # labels at the end of the lines instead of a legend, pushed apart so they do not overlap
    ends = cum.iloc[-1].sort_values()
    y_lab, prev = {}, 0
    for name in ends.index:
        y_lab[name] = max(ends[name], prev * 1.12)
        prev = y_lab[name]
    for name in ends.index:
        label = f'Static mix ({w_static:.0%} stocks)' if name == 'Static mix' else name
        ax.annotate(f'{label}  {ends[name]:.2f}', (cum.index[-1], y_lab[name]), xytext=(6, 0),
                    textcoords='offset points', va='center', fontsize=8.5,
                    color=INK if name == 'Strategy' else COL[name] if name != 'Short Treasuries' else MUTED,
                    fontweight='bold' if name == 'Strategy' else 'normal')
    ax.set_yscale('log'); ax.set_yticks([0.5, 1, 2, 4, 8])
    ax.yaxis.set_major_formatter(mtick.FuncFormatter(lambda v, _: f'{v:g}'))
    ax.yaxis.set_minor_formatter(mtick.NullFormatter())
    ax.set_xlim(cum.index[0], cum.index[-1] + pd.Timedelta(days=1500))
    ax.spines['bottom'].set_bounds(ax.get_xlim()[0], plt.matplotlib.dates.date2num(cum.index[-1]))
    ax.grid(axis='x', visible=False)
    ax.set_ylabel('Value of 1 USD, log scale')
    st.markdown('<h3>Value of one dollar invested in January 2008</h3>', unsafe_allow_html=True)
    show(fig)
    html_block('<div class="note">After trading costs. On a log scale equal distances are equal percentage '
               'changes. VTINX (Vanguard Target Retirement Income) is a real fund for retirees; its fees are in '
               'its price.</div>')

    n_years = len(d['months']) / 12
    rows = {}
    for c in L.columns:
        p, q = perf_static[c], perf_spy[c]
        rows[c] = {
            'Average return a year': pct(p['Annualized average return']),
            'Volatility a year': pct(p['Annualized volatility']),
            'Sharpe ratio (standard error)': f"{p['Sharpe ratio']:.2f} ({sg.sharpe_se(p['Sharpe ratio'], n_years):.2f})",
            'Largest fall, month-end': f"−{p['Maximum drawdown']:.2%}",
            'Beta vs static mix': '–' if c == 'Static mix' else f"{p['Beta']:.2f}",
            'Alpha vs static mix (t)': '–' if c == 'Static mix' else f"{p['Alpha (annualized)']:.2%} ({p['t-statistic of alpha']:.2f})",
            'Information ratio vs static mix': '–' if c == 'Static mix' else f"{p['Information ratio']:.2f}",
            'Beta vs S&P 500': '–' if c == 'S&P 500' else f"{q['Beta']:.2f}",
            'Alpha vs S&P 500 (t)': '–' if c == 'S&P 500' else f"{q['Alpha (annualized)']:.2%} ({q['t-statistic of alpha']:.2f})",
            'Information ratio vs S&P 500': '–' if c == 'S&P 500' else f"{q['Information ratio']:.2f}",
        }
    st.markdown('<h3>Performance and risk measures</h3>', unsafe_allow_html=True)
    html_block(table_html(pd.DataFrame(rows)))
    html_block(f'<div class="note">Monthly log returns after costs; means × 12, standard deviations × √12. '
               f'The Sharpe ratio uses the T-bill rate of the previous month (FRED TB3MS); its standard error '
               f'follows Lo (2002). Beta is not annualized. A t-statistic above about 2 means an alpha is '
               f'unlikely to be luck. The static mix holds a fixed {w_static:.1%} in VYM, the target volatility '
               f'divided by the S&P 500\'s volatility from 1993 to 2007 ({d["vol_pre"]:.1%}), so it moves with '
               f'the target you choose.</div>')

# ----------------------------------------------------------------------------------------------- risk
with tab2:
    left, right = st.columns(2, gap='large')
    with left:
        st.markdown('<h3>Stock share held each month</h3>', unsafe_allow_html=True)
        fig2, ax2 = plt.subplots(figsize=(6, 3.6))
        ax2.fill_between(bt.index, 0, bt['w_eq'].values, color=COL['Strategy'], alpha=0.9, lw=0, step='post')
        ax2.axhline(w_max, color=INK, ls=(0, (4, 3)), lw=0.8)
        ax2.annotate(f'cap {w_max:.0%}', (bt.index[0], w_max), xytext=(0, 4), textcoords='offset points',
                     fontsize=8, color=INK)
        ax2.axhline(w_static, color=COL['Static mix'], lw=1.4)
        ax2.annotate(f'static mix {w_static:.0%}', (bt.index[-1], w_static), xytext=(4, 0),
                     textcoords='offset points', fontsize=8, color=COL['Static mix'], va='center',
                     annotation_clip=False)
        ax2.set_ylim(0, max(w_max, bt['w_eq'].max()) * 1.15)
        ax2.yaxis.set_major_formatter(mtick.PercentFormatter(1.0, decimals=0))
        ax2.grid(axis='x', visible=False)
        show(fig2)
        n_years = len(bt) / 12
        html_block(f"<div class='note'>Average {bt['w_eq'].mean():.1%}, lowest {bt['w_eq'].min():.1%}; at the cap "
                   f"in {int((bt['w_eq'] >= w_max - 1e-9).sum())} of {len(bt)} months. Turnover "
                   f"{bt['turnover'].iloc[1:].sum() / n_years:.0%} of the portfolio a year (static mix "
                   f"{static['turnover'].iloc[1:].sum() / n_years:.0%}).</div>")
    with right:
        st.markdown('<h3>Loss since the previous peak</h3>', unsafe_allow_html=True)
        fig3, ax3 = plt.subplots(figsize=(6, 3.6))
        path = L.cumsum().apply(np.exp)
        for name in ['S&P 500', 'VTINX', 'Static mix', 'Strategy']:
            hwm = np.maximum(path[name].cummax(), 1.0)
            dd = -(hwm - path[name]) / hwm
            if name == 'Strategy':
                ax3.fill_between(dd.index, dd.values, 0, color=COL[name], alpha=0.85, lw=0, zorder=3, label=name)
            else:
                ax3.plot(dd, color=COL[name], lw=1.0, label=name)
        ax3.axhline(-MAX_LOSS, color=BAD, ls=(0, (4, 3)), lw=0.9, zorder=4)
        ax3.annotate('client limit −10%', (path.index[-1], -MAX_LOSS), xytext=(4, 0),
                     textcoords='offset points', fontsize=8, color=BAD, va='center', annotation_clip=False)
        ax3.set_ylim(-0.55, 0.02)
        ax3.yaxis.set_major_formatter(mtick.PercentFormatter(1.0, decimals=0))
        ax3.grid(axis='x', visible=False)
        ax3.legend(loc='lower left', ncol=2)
        show(fig3)
        html_block('<div class="note">Month-end values, the way the client reads the monthly statement. Within a '
                   'month the falls were deeper; the notebook reports the daily values.</div>')

# ----------------------------------------------------------------------------------------------- retirement
with tab3:
    html_block(f'<div class="section-lead">A retiree starts with <b>USD {sg.W0:,.0f}</b> in January 2008 and '
               f'withdraws <b>{rate:.2%}</b> of that amount a year, paid monthly and raised with consumer prices.'
               f'</div>')
    st.markdown('<h3>What actually happened, 2008 to 2025</h3>', unsafe_allow_html=True)
    fig4, ax4 = plt.subplots(figsize=(10, 3.4))
    hist = {}
    for name in ['Short Treasuries', 'VTINX', 'S&P 500', 'Static mix', 'Strategy']:
        p, paid = sg.history_path(rets[name], d['infl'], rate)
        ax4.plot(p / 1e6, color=COL[name], lw=2.3 if name == 'Strategy' else 1.2, label=name,
                 zorder=3 if name == 'Strategy' else 2)
        hist[name] = {'Withdrawn 2008–2025': f'{paid:,.0f}', 'Left at the end of 2025': f'{p.iloc[-1]:,.0f}',
                      'Lowest value': f'{p.min():,.0f}'}
    ax4.axhline(1, color=INK, ls=(0, (4, 3)), lw=0.8)
    ax4.set_ylabel('USD million'); ax4.grid(axis='x', visible=False)
    ax4.legend(ncol=5, loc='upper center', bbox_to_anchor=(0.5, -0.1))
    show(fig4)
    hist_tab = pd.DataFrame(hist)[['Strategy', 'Static mix', 'VTINX', 'S&P 500', 'Short Treasuries']]
    html_block(table_html(hist_tab))
    html_block('<div class="note">Nominal USD. One history is one sequence of returns; the simulation below '
               'reshuffles it.</div>')

    st.markdown(f'<h3>{n_sim:,} simulated {years}-year retirements</h3>', unsafe_allow_html=True)
    real = (1 + rets).div(1 + d['infl'], axis=0) - 1
    mc = monte_carlo(real, rate, years, n_sim)
    cards = ''
    for name in ['Strategy', 'Static mix', 'VTINX', 'S&P 500']:
        ok = mc.loc['Money lasts', name]
        verdict = (f'<b class="good">meets</b> the 90% criterion' if ok >= 0.9
                   else f'<b class="bad">misses</b> the 90% criterion')
        cards += kpi(f'{name}: money lasts {years} years', f'{ok:.1%}', verdict, '' if ok >= 0.9 else 'bad')
    html_block(f'<div class="kpis">{cards}</div>')
    show_mc = mc[['Strategy', 'Static mix', 'VTINX', 'S&P 500', 'Short Treasuries']].copy().astype(object)
    for r_ in show_mc.index:
        show_mc.loc[r_] = [f'{v:,.0f}' if 'USD' in r_ else f'{v:.1%}' for v in mc.loc[r_, show_mc.columns]]
    html_block(table_html(show_mc))
    html_block('<div class="note">Each retirement strings together randomly drawn 12-month blocks of the historical '
               'monthly returns after inflation, so bad months stay together; withdrawals are constant after '
               'inflation. Same random seed as the notebook. The simulation cannot produce a month worse than the '
               'worst month of the sample, so the probabilities are estimates, not forecasts.</div>')

html_block('<div class="footer">Group_BI · 2270 Financial Modeling, Nova SBE · Data: Yahoo Finance via yfinance '
           '(VYM, SHV, SPY, VTINX) and FRED (TB3MS, CPIAUCSL) · Past performance is not a reliable indicator of '
           'future results.</div>')
