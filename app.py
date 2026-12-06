import streamlit as st

import charts
import data_loader as dl
import processing as proc
from datetime import date

st.set_page_config(page_title="F1 Telemetry Dashboard", layout="wide")
st.title("F1 Telemetry Dashboard")


# ---- cached wrappers -------------------------------------------------------
# cache_resource: for big non-serialisable objects (the FastF1 Session)
@st.cache_resource(show_spinner="Loading session (first time can take a few minutes)...")
def get_session(year, event, stype):
    return dl.load_session(year, event, stype)


# cache_data: for DataFrames (serialisable)
@st.cache_data(show_spinner="Aggregating telemetry...")
def get_per_lap(_session, key):
    return proc.aggregate_telemetry_per_lap(_session)


# ---- sidebar ---------------------------------------------------------------
year = st.sidebar.selectbox("Season", list(range(date.today().year, 2017, -1)))
event = st.sidebar.selectbox("Grand Prix", dl.get_event_names(year))
stype = st.sidebar.selectbox("Session", ["R", "Q", "S", "FP1", "FP2", "FP3"])

if not st.sidebar.button("Load session", type="primary") and "loaded" not in st.session_state:
    st.info("Pick a race in the sidebar and press **Load session**.")
    st.stop()
st.session_state["loaded"] = True

session = get_session(year, event, stype)
key = f"{year}-{event}-{stype}"
drivers = sorted(session.laps["Driver"].unique())

# ---- tabs ------------------------------------------------------------------
t1, t2, t3, t4, t5 = st.tabs(
    ["Overview", "Lap comparison", "Tyre degradation", "Race strategy", "Driver stats"]
)

with t1:
    counts = dl.count_telemetry_records(session)
    c1, c2, c3 = st.columns(3)
    c1.metric("Car-data records", f"{counts['car_data']:,}")
    c2.metric("Position records", f"{counts['pos_data']:,}")
    c3.metric("Total raw records", f"{counts['total']:,}")
    st.caption("Raw telemetry rows processed for this session.")
    st.dataframe(session.results[["Abbreviation", "TeamName", "Position", "GridPosition", "Status"]])

with t2:
    a, b = st.columns(2)
    da = a.selectbox("Driver A", drivers, index=0)
    db = b.selectbox("Driver B", drivers, index=min(1, len(drivers) - 1))
    if st.button("Compare fastest laps"):
        tel_a, tel_b, delta, la, lb = proc.compare_laps(session, da, db)
        st.write(f"**{da}** {la['LapTime']} vs **{db}** {lb['LapTime']}")
        st.plotly_chart(charts.lap_comparison_chart(tel_a, tel_b, delta, da, db),
                        use_container_width=True)

with t3:
    laps_df, slopes = proc.tyre_degradation(session)
    pick = st.multiselect("Drivers", drivers, default=drivers[:3], key="deg")
    if pick:
        st.plotly_chart(charts.tyre_deg_chart(laps_df, pick), use_container_width=True)
        st.dataframe(slopes[slopes["Driver"].isin(pick)])
        st.caption("DegSecPerLap = seconds lost per extra lap of tyre age (positive = degrading).")

with t4:
    stints = proc.stint_table(session)
    order = session.results["Abbreviation"].tolist()
    st.plotly_chart(charts.strategy_chart(stints, order), use_container_width=True)

with t5:
    per_lap = get_per_lap(session, key)
    summary = proc.driver_summary(per_lap)
    metric = st.selectbox("Metric", ["AvgSpeed", "TopSpeed", "FullThrottlePct", "BrakePct"])
    st.plotly_chart(charts.driver_bar_chart(summary, metric, metric), use_container_width=True)
    st.dataframe(summary)
