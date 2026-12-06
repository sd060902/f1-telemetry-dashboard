"""
FastF1 downloads timing + telemetry from F1's live-timing API. A session can
be 100+ MB the first time, so we enable an on-disk cache: the first load is
slow, every later load of the same session is fast.
"""
from pathlib import Path

import fastf1

import fastf1.logger
fastf1.logger.set_log_level("DEBUG")

CACHE_DIR = Path(__file__).parent / "cache"
CACHE_DIR.mkdir(exist_ok=True)
fastf1.Cache.enable_cache(str(CACHE_DIR))


def get_event_names(year: int) -> list[str]:
    """Names of all race weekends in a season (e.g. 'Monaco Grand Prix')."""
    schedule = fastf1.get_event_schedule(year, include_testing=False)
    return schedule["EventName"].tolist()


def load_session(year: int, event: str, session_type: str = "R"):
    """
    Download (or read from cache) one session.
    session_type: 'R' race, 'Q' qualifying, 'S' sprint, 'FP1'/'FP2'/'FP3'.
    """
    session = fastf1.get_session(year, event, session_type)
    # telemetry=True -> per-car speed/throttle/brake/gear/RPM/DRS samples
    # laps=True      -> lap times, stints, tyre compound, pit in/out
    session.load(telemetry=True, laps=True, weather=False, messages=False)
    return session


def count_telemetry_records(session) -> dict:
    """
    Honest record count for the session.
    session.car_data[driver]  -> raw speed/throttle/brake/rpm/gear samples
    session.pos_data[driver]  -> raw X/Y/Z track-position samples
    Each ROW is one record. Put the number this prints on your resume.
    """
    car = sum(len(df) for df in session.car_data.values())
    pos = sum(len(df) for df in session.pos_data.values())
    return {"car_data": car, "pos_data": pos, "total": car + pos}
