# App (work in progress)

Placeholder Streamlit front-end for the strategy in
`../Volatility_Managed_Dividend_Strategy_v2.ipynb`.

**Status:** scaffold only — not the current priority. The group is first
finishing the backtest notebook on `main`; this branch exists so the app
has somewhere to grow into once that's done, instead of starting from zero.

## Run it

```bash
pip install -r app/requirements.txt
streamlit run app/app.py
```

## Next steps

1. Factor the notebook's data download, signal construction and backtest
   engine into a shared module (e.g. `app/strategy.py`) that both the
   notebook and the app import, instead of duplicating the logic.
2. Connect the sidebar parameters in `app.py` to that engine.
3. Add the cumulative-performance chart and metrics table from the
   notebook's Section 5.
