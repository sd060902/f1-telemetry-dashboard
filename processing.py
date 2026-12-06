"""
The data-processing pipeline: raw FastF1 objects -> clean Pandas DataFrames
that the charts can plot directly. No plotting and no Streamlit in here.
"""
import numpy as np
import pandas as pd

# ---------------------------------------------------------------- 1. LAP COMPARISON
def get_lap(session, driver: str, lap_number: int | None = None):
    """Return one Lap object. lap_number=None -> that driver's fastest lap."""
    laps = session.laps.pick_drivers(driver)
    if lap_number is None:
        return laps.pick_fastest()
    return laps.pick_laps(lap_number).iloc[0]


def compare_laps(session, driver_a, driver_b, lap_a=None, lap_b=None):
    la = get_lap(session, driver_a, lap_a)
    lb = get_lap(session, driver_b, lap_b)

    # Car data for each lap, with a Distance column (metres) added
    tel_a = la.get_car_data(interpolate_edges=True).add_distance()
    tel_b = lb.get_car_data(interpolate_edges=True).add_distance()

    # Time (s) since the lap started, at each telemetry sample
    t_a = tel_a["Time"].dt.total_seconds().to_numpy()
    t_b = tel_b["Time"].dt.total_seconds().to_numpy()

    # For every point on A's distance axis, find the time B reached that same
    # point on track (np.interp), then subtract A's time. Positive = B is slower.
    delta = np.interp(tel_a["Distance"], tel_b["Distance"], t_b) - t_a

    return tel_a, tel_b, delta, la, lb


# ---------------------------------------------------------------- 2. TELEMETRY AGGREGATION
def aggregate_telemetry_per_lap(session) -> pd.DataFrame:
    """
    The heavy step: take ~1M raw samples and collapse them to one row per
    driver per lap (avg/max speed, % full throttle, % braking).

    Raw car data has timestamps but NO lap number. So we assign laps with
    pd.merge_asof: for each sample, find the latest lap whose start time is
    <= the sample time, then drop samples that fall after that lap ended.
    This is vectorised (fast) instead of looping over every lap.
    """
    out = []
    for drv in session.drivers:
        abbr = session.get_driver(drv)["Abbreviation"]
        laps = session.laps.pick_drivers(abbr)
        laps = laps.dropna(subset=["LapStartTime", "Time"])
        if laps.empty or drv not in session.car_data:
            continue

        laps_t = (
            laps[["LapNumber", "LapStartTime", "Time"]]
            .rename(columns={"Time": "LapEndTime"})
            .sort_values("LapStartTime")
        )
        car = session.car_data[drv][["SessionTime", "Speed", "Throttle", "Brake"]]
        car = car.sort_values("SessionTime")

        tagged = pd.merge_asof(
            car, laps_t,
            left_on="SessionTime", right_on="LapStartTime",
            direction="backward",
        )
        # keep only samples that happened *inside* the lap
        tagged = tagged[tagged["SessionTime"] <= tagged["LapEndTime"]]

        agg = tagged.groupby("LapNumber").agg(
            AvgSpeed=("Speed", "mean"),
            MaxSpeed=("Speed", "max"),
            FullThrottlePct=("Throttle", lambda s: (s >= 99).mean() * 100),
            BrakePct=("Brake", lambda s: s.mean() * 100),
            Samples=("Speed", "size"),
        ).reset_index()
        agg["Driver"] = abbr
        out.append(agg)

    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def driver_summary(per_lap: pd.DataFrame) -> pd.DataFrame:
    """One row per driver, averaged over the race."""
    return (
        per_lap.groupby("Driver")
        .agg(
            AvgSpeed=("AvgSpeed", "mean"),
            TopSpeed=("MaxSpeed", "max"),
            FullThrottlePct=("FullThrottlePct", "mean"),
            BrakePct=("BrakePct", "mean"),
        )
        .round(1)
        .reset_index()
        .sort_values("AvgSpeed", ascending=False)
    )


# ---------------------------------------------------------------- 3. TYRE DEGRADATION
def tyre_degradation(session) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Returns (clean_laps, slopes).
    clean_laps: representative laps (no pit laps, no slow/SC laps) with
                LapTimeSec and TyreLife (laps run on that set of tyres).
    slopes:     per driver+stint, seconds LOST per extra lap of tyre age,
                from a straight-line fit (np.polyfit degree 1).
    """
    laps = session.laps.pick_wo_box().pick_quicklaps().copy()
    laps = laps.dropna(subset=["LapTime", "TyreLife", "Compound"])
    laps["LapTimeSec"] = laps["LapTime"].dt.total_seconds()

    rows = []
    for (drv, stint, comp), g in laps.groupby(["Driver", "Stint", "Compound"]):
        if len(g) < 5:          # too few laps for a meaningful trend
            continue
        slope, _ = np.polyfit(g["TyreLife"], g["LapTimeSec"], 1)
        rows.append({"Driver": drv, "Stint": stint, "Compound": comp,
                     "Laps": len(g), "DegSecPerLap": round(slope, 3)})
    return laps, pd.DataFrame(rows)


# ---------------------------------------------------------------- 4. RACE STRATEGY
def stint_table(session) -> pd.DataFrame:
    """One row per stint: which tyre, which laps. Feeds the strategy chart."""
    laps = session.laps
    st = (
        laps.groupby(["Driver", "Stint", "Compound"])
        .agg(StartLap=("LapNumber", "min"), EndLap=("LapNumber", "max"))
        .reset_index()
    )
    st["Laps"] = st["EndLap"] - st["StartLap"] + 1
    return st
