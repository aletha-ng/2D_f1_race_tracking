"""
test_telemetry.py
-----------------
Simple test script to verify all telemetry.py functions chain together
correctly before wiring into the FastAPI layer.

Run from the project root:
    python scripts/test_telemetry.py
"""

import sys
import os
import pandas as pd

# Add backend/ to path so we can import from it
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))

from f1_telemetry import (
    fetch_session,
    fetch_drivers,
    fetch_laps,
    fetch_location_data,
    build_interpolated_data,
    build_figure,
)

# ── CONFIG ────────────────────────────────────────────────────────────────────
# Change these to test a different race
COUNTRY      = "Belgium"
SESSION_NAME = "Race"
YEAR         = 2023
LAP_INDEX    = 4        # which clean lap to use (0-based, skip lap 1 chaos)
INTERVAL     = 0.25     # interpolation interval in seconds
# ─────────────────────────────────────────────────────────────────────────────


def run_tests():

    # ── Step 1: fetch session ─────────────────────────────────────────────────
    print("\n── Step 1: fetch_session ─────────────────────────────")
    session = fetch_session(COUNTRY, SESSION_NAME, YEAR)
    print(f"  session_key      : {session['session_key']}")
    print(f"  circuit          : {session['circuit_short_name']}")
    print(f"  date_start       : {session['date_start']}")
    print(f"  date_end         : {session['date_end']}")
    assert isinstance(session, dict), "fetch_session should return a dict"
    assert "session_key" in session, "session dict missing session_key"
    print("  ✓ fetch_session passed")


    # ── Step 2: fetch drivers ─────────────────────────────────────────────────
    print("\n── Step 2: fetch_drivers ─────────────────────────────")
    drivers = fetch_drivers(session["session_key"])
    print(f"  drivers found    : {len(drivers)}")
    for d in drivers:
        print(f"    {d['driver_number']:>3} - {d.get('name_acronym','?')} ({d.get('team_name','?')})")
    assert isinstance(drivers, list), "fetch_drivers should return a list"
    assert len(drivers) > 0, "fetch_drivers returned empty list"
    print("  ✓ fetch_drivers passed")


    # ── Step 3: fetch laps ────────────────────────────────────────────────────
    print("\n── Step 3: fetch_laps ────────────────────────────────")
    ref_driver_num = drivers[0]["driver_number"]
    clean_laps = fetch_laps(session["session_key"], ref_driver_num)
    print(f"  clean laps found : {len(clean_laps)}")
    chosen_lap = clean_laps[LAP_INDEX]
    print(f"  chosen lap       : lap {chosen_lap['lap_number']}")
    print(f"  lap duration     : {chosen_lap['lap_duration']}s")
    print(f"  lap date_start   : {chosen_lap['date_start']}")
    assert isinstance(clean_laps, list), "fetch_laps should return a list"
    assert len(clean_laps) > LAP_INDEX, f"not enough clean laps (found {len(clean_laps)}, need >{LAP_INDEX})"
    print("  ✓ fetch_laps passed")


    # ── Step 4: fetch location data ───────────────────────────────────────────
    print("\n── Step 4: fetch_location_data ───────────────────────")
    from datetime import datetime, timedelta

    lap_start_dt = datetime.fromisoformat(chosen_lap["date_start"])
    lap_end_dt   = lap_start_dt + timedelta(seconds=chosen_lap["lap_duration"])
    slice_start_str = lap_start_dt.strftime("%Y-%m-%dT%H:%M:%S.%f")
    slice_end_str   = lap_end_dt.strftime("%Y-%m-%dT%H:%M:%S.%f")

    driver_numbers = [d["driver_number"] for d in drivers]

    location_data_per_driver = fetch_location_data(
        session["session_key"],
        driver_numbers,
        slice_start_str,
        slice_end_str,
    )
    print(f"  drivers with data: {len(location_data_per_driver)}")
    for driver_num, data in location_data_per_driver.items():
        print(f"    driver {driver_num:>3}: {len(data)} rows")
    assert isinstance(location_data_per_driver, dict), "fetch_location_data should return a dict"
    assert len(location_data_per_driver) > 0, "fetch_location_data returned empty dict"
    print("  ✓ fetch_location_data passed")


    # ── Step 5: build interpolated data ──────────────────────────────────────
    print("\n── Step 5: build_interpolated_data ───────────────────")
    lap_start_ts = pd.Timestamp(chosen_lap["date_start"])
    circuit_name = session["circuit_short_name"]

    interpolated, t_common = build_interpolated_data(
        location_data_per_driver,
        lap_start_ts,
        circuit_name,
        interval=INTERVAL,
    )
    print(f"  shared frames    : {len(t_common)}")
    print(f"  time range       : {t_common[0]:.2f}s → {t_common[-1]:.2f}s")
    print(f"  drivers interp   : {len(interpolated)}")
    assert isinstance(interpolated, dict), "build_interpolated_data should return a dict"
    assert len(t_common) > 0, "t_common is empty"
    print("  ✓ build_interpolated_data passed")


    # ── Step 6: build figure ──────────────────────────────────────────────────
    print("\n── Step 6: build_figure ──────────────────────────────")
    fig = build_figure(
        interpolated,
        t_common,
        location_data_per_driver,
        drivers,
        session,
        chosen_lap,
    )
    assert fig is not None, "build_figure returned None"
    assert len(fig.frames) == len(t_common), (
        f"frame count mismatch: {len(fig.frames)} frames vs {len(t_common)} timesteps"
    )
    print(f"  frames in figure : {len(fig.frames)}")
    print(f"  traces in figure : {len(fig.data)}")
    print("  ✓ build_figure passed")


    # ── All passed ────────────────────────────────────────────────────────────
    print("\n── All tests passed ✓ ────────────────────────────────")
    print("Showing figure...")
    fig.show()


if __name__ == "__main__":
    run_tests()