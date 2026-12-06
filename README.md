## Demo note
The hosted demo runs on a **pre-cached session**, because the app can't fetch live F1 data from the cloud host.

**How to use it:**
1. In the sidebar, set **Season** to `2022`, **Grand Prix** to `Spanish Grand Prix` and **Session** to `R`.
2. Press **Load session**.

**Available in the demo:**
- 2022 Spanish Grand Prix (Race)

Any other race will show an error. To load any race, run the app locally:

    pip install -r requirements.txt
    streamlit run app.py

## Screenshots

### Lap comparison
![Lap comparison](screenshots/lap-comparison.png)

### Tyre degradation
![Tyre degradation](screenshots/tyre-degradation.png)

### Race strategy
![Race strategy](screenshots/race-strategy.png)

### Driver stats
![Driver stats](screenshots/driver-stats.png)

# F1 Telemetry Dashboard

Interactive Streamlit dashboard built on FastF1 telemetry: lap comparisons, tyre degradation, race strategy and per-driver telemetry stats.

## Run
```bash
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```
First load of a race downloads data (can take a few minutes); it's cached in `./cache` afterwards.

## Structure
| File | Role |
|---|---|
| `data_loader.py` | FastF1 session loading, caching, raw record counting |
| `processing.py` | Pandas pipeline: lap comparison, per-lap telemetry aggregation, tyre degradation, stints |
| `charts.py` | Plotly figure builders |
| `app.py` | Streamlit UI (tabs, caching) |

## How it works
1. **Load**: `session.load()` pulls car data (speed/throttle/brake/gear/RPM/DRS) and position data per driver.
2. **Aggregate**: raw samples have timestamps but no lap number, so `merge_asof` tags each sample with its lap; `groupby` collapses to one row per driver per lap.
3. **Tyre degradation**: remove pit/slow laps, then fit lap time vs tyre age (`np.polyfit`); the slope is seconds lost per lap.
4. **Strategy**: group laps by (driver, stint, compound) and draw a Gantt chart.
5. **Lap comparison**: `fastf1.utils.delta_time` aligns two laps on distance and gives the running time gap.
