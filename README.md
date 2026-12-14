# DMAIC case study: store sales forecasting and promo ROI (Rossmann data)

Streamlit dashboard with five tabs: Define, Measure, Analyze, Improve (AI forecast + promo ROI), Control.

## Run it

```bash
cd rossmann-dmaic
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Opens at http://localhost:8501. First load takes about 20 seconds (it trains the forecast model, then caches it).

## Files

- `app.py` the dashboard
- `analysis.py` data prep, hypothesis tests, promo lift, forecast model, ROI maths
- `data/train.csv.gz`, `data/store.csv` the Rossmann data (already included)
- `REPORT.md` the written report

## Data

Rossmann Store Sales, Kaggle: https://www.kaggle.com/competitions/rossmann-store-sales/data
(1,115 German drugstores, daily sales Jan 2013 to Jul 2015.) To use your own download, put Kaggle's
`train.csv` (gzip it to `train.csv.gz`, or change the filename in `analysis.py`) and `store.csv` in `data/`.
The copy included here came from a public GitHub mirror (github.com/juniorcl/rossman-store-sales) and is
byte-identical to a second mirror, 1,017,209 rows.

## Look and feel

- Theme colours are in `.streamlit/config.toml`; layout styling and the clothing illustrations are in `ui.py`.
- To swap the drawn clothing illustrations for real photos, put `define.jpg`, `measure.jpg` and so on in `assets/`
  (see `assets/README.txt`).
