from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime, timedelta

import pandas as pd
import sys, os

# # GET /api/sessions
# params: country, session_name, year 
# calls: fetch_session, fetch_drivers, fetch_laps 
# returns: session info, driver, list of available laps 

# GET /api/replay 
# params: session_key, lap_number, interval (optional)
# calls: fetch_location_data + build_interpolated_data + build_figure
# returns: fig.to_json() — the complete Plotly figure as JSON for the frontend to render

sys.path.insert(0, os.path.dirname(__file__))
from f1_telemetry import (
    fetch_session,
    fetch_session_by_key,
    fetch_drivers,
    fetch_laps,
    fetch_location_data,
    build_interpolated_data,
    build_figure,
)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {"status": "ok", "message": "F1 Telemetry API is running."}

@app.get("/api/sessions")
def get_session(country: str, session_name: str, year: int):
    try: 
        session = fetch_session(country, session_name, year)
        drivers = fetch_drivers(session["session_key"])
        clean_laps = fetch_laps(session["session_key"], drivers[0]["driver_number"])
        
        return{
            "session_key": session["session_key"],
            "country_name": session["country_name"],
            "circuit_short_name": session["circuit_short_name"],
            "date_start": session["date_start"],
            "year": session["year"],
            "laps": [
                {
                    "lap_number": lap["lap_number"],
                    "lap_duraction": lap["lap_duration"],
                    "date_start": lap["date_start"],
                }
                for lap in clean_laps
            ]   
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/replay")
def get_replay(session_key: int, lap_number: int, interval: float = 0.25):
    try:
        drivers = fetch_drivers(session_key)
        
        driver_numbers = []
        for d in drivers:
            driver_numbers.append(d["driver_number"])
        
        clean_laps = fetch_laps(session_key, driver_numbers[0])
        
        chosen_lap = next(
            (lap for lap in clean_laps if lap["lap_number"] == lap_number),
            None
        )
        
        if not chosen_lap:
            raise HTTPException(
                status_code=404,
                detail=f"Lap {lap_number} not found in session {session_key}"
            )
        
        lap_start_dt = datetime.fromisoformat(chosen_lap["date_start"])
        lap_end_dt = lap_start_dt + timedelta(seconds=chosen_lap["lap_duration"])
        slice_start_str = lap_start_dt.strftime("%Y-%m-%dT%H:%M:%S.%f")
        slice_end_str = lap_end_dt.strftime("%Y-%m-%dT%H:%M:%S.%f")
        
        location_data = fetch_location_data(
            session_key, driver_numbers, slice_start_str, slice_end_str
        )
        
        lap_start_ts = pd.Timestamp(chosen_lap["date_start"])
        
        #Helper: fetch_session_by_key
        session = fetch_session_by_key(session_key)
        circuit_name = session["circuit_short_name"]
        
        interpolated, t_common = build_interpolated_data(
            location_data, lap_start_ts, circuit_name, interval
        )
        
        fig = build_figure(
            interpolated, t_common, location_data, drivers, session, chosen_lap
        )
        
        return{"figure": fig.to_json()}
    
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

            