"""
Volatility-Managed Dividend Income Strategy — Streamlit app (skeleton)
=======================================================================

Placeholder front-end for the backtest in
`Volatility_Managed_Dividend_Strategy_v2.ipynb` (main branch).

Status: scaffold only. The group's priority right now is finishing the
notebook/report; this app is prepared so the strategy logic can be wired
in later without starting from scratch. Run with:

    pip install -r app/requirements.txt
    streamlit run app/app.py

TODO (once the notebook's logic is final):
- Factor the notebook's data-download, signal and backtest-engine cells
  into importable functions (e.g. in a `strategy.py` module) so both the
  notebook and this app call the same code instead of duplicating it.
- Wire the sidebar parameters below into that shared backtest engine.
- Render the cumulative-performance chart and the key metrics table
  (Sharpe, alpha, beta, information ratio) from Section 5 of the notebook.
"""

import streamlit as st

st.set_page_config(
    page_title="Volatility-Managed Dividend Income Strategy",
    layout="wide",
)

st.title("Volatility-Managed Dividend Income Strategy for Retirees")
st.caption(
    "2270 Financial Modeling — group assignment. This app is a scaffold; "
    "the strategy logic still lives in the backtest notebook on `main`."
)

st.info(
    "This is a placeholder. The group is first finishing the backtest "
    "notebook (data, signals, performance, Monte Carlo); once that is "
    "stable, its logic will be wired into the controls below.",
    icon="🚧",
)

with st.sidebar:
    st.header("Strategy parameters")
    target_vol = st.slider("Target volatility (σ*)", 2, 15, 6, help="%") / 100
    min_eq, max_eq = st.slider(
        "Equity share bounds", 0, 100, (10, 50), help="% of the portfolio"
    )
    vol_window = st.selectbox(
        "Volatility estimation window (trading days)", [20, 60, 120], index=1
    )
    dividend_yield_min = st.slider("Minimum dividend yield", 0.0, 10.0, 3.0) / 100
    tc_rate_bps = st.slider("Transaction cost (bps)", 0, 50, 10)

st.subheader("Preview")
st.write(
    f"""
    - Target volatility: **{target_vol:.0%}**
    - Equity share range: **{min_eq}%–{max_eq}%**
    - Volatility window: **{vol_window} trading days**
    - Minimum dividend yield for inclusion: **{dividend_yield_min:.1%}**
    - Transaction cost: **{tc_rate_bps} bps**
    """
)
st.caption(
    "No backtest is run yet — these controls just mirror the notebook's "
    "Section 1 parameters so the UI is ready for the real engine."
)
