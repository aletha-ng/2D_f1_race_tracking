import json
import os
import time
from datetime import datetime, timedelta
from urllib.request import urlopen

import pandas as pd
import numpy as np
import plotly as pl
import plotly.colors as pc
import plotly.express as px
import plotly.graph_objects as go
import requests
import scipy as scp
from scipy.interpolate import interp1d

from f1_constants import TEAM_COLORS, CIRCUIT_ROTATION, ROTATION_TRANSFORMS

CACHE_DIR = "cache"
os.makedirs(CACHE_DIR, exist_ok=True)

# Main Functions
# fetch_session:            returns full session dict
# fetch_drivers:            returns list of drivers in session key
# fetch_laps:               returns list of clean laps 
# fetch_location_data:      returns location_data for each driver 
# build_interpolated_data:  returns interpolated dict for driver coords during laps 
# build_figure:             returns and builds the actual track and driver figure and animations

#Fetch session
def fetch_session(country_name: str, 
                  session_name: str, 
                  year: int
                  ) -> dict:
    
    session_response = requests.get(
        "https://api.openf1.org/v1/sessions",
        params={
            "country_name": country_name,
            "session_name": session_name,
            "year": year,
        },
    )
    
    session_response.raise_for_status()
    sessions = session_response.json()
    
    if not sessions:
        raise ValueError(f"No sessions found for {country_name} {session_name} {year}")
    
    return sessions[0]


#Fetch session by key 
def fetch_session_by_key(session_key: int) -> dict:
    response = requests.get(
        "https://api.openf1.org/v1/sessions",
        params={"session_key": session_key},
    )
    
    response.raise_for_status()
    sessions = response.json()
    
    if not sessions:
        raise ValueError(f"No session found for session key {session_key}")
    return sessions[0]
   

#Fetch drivers
def fetch_drivers(session_key: int) -> list:
    driver_response = requests.get(
        "https://api.openf1.org/v1/drivers",
        params={"session_key": session_key},
    )
    
    driver_response.raise_for_status()
    drivers = driver_response.json()
    
    if not drivers:
        raise ValueError(f"No drivers found for session key {session_key}")
    
    return drivers


#Fetch lap endpoints
def fetch_laps(session_key: int, driver_number: int) -> list:
    laps_response = requests.get(
        "https://api.openf1.org/v1/laps",
        params={
            "session_key": session_key,
            "driver_number": driver_number,
        },
    )
    
    laps_response.raise_for_status()
    laps = laps_response.json()
    
    if not laps:
        raise ValueError(f"No laps found for session key {session_key} and driver number {driver_number}")
    
    clean_lap = []
    
    for lap in laps:
        has_start = lap.get("date_start")
        has_duration = lap.get("lap_duration")
        is_pit_out = lap.get("is_pit_out_lap")
        
        if has_start and has_duration and not is_pit_out:
            clean_lap.append(lap)
    
    return clean_lap


#Fetch location
def fetch_location_data(session_key: int, 
                        driver_numbers: list, 
                        slice_start_str: str, 
                        slice_end_str: str
                        ) -> dict:
    location_data_per_driver = {}
    
    for driver_num in driver_numbers:
        cache_file = f"{CACHE_DIR}/session_{session_key}_driver_{driver_num}_{slice_start_str[:10]}.json"
        
        if os.path.exists(cache_file):
            with open(cache_file) as f:
                data = json.load(f)
            print(f"Loaded cached data for driver {driver_num} from {cache_file}")
        else:  
            response = requests.get(
                "https://api.openf1.org/v1/location",
                params={
                    "session_key": session_key,
                    "driver_number": driver_num,
                    "date>": slice_start_str,
                    "date<": slice_end_str,
                },
            )
            response.raise_for_status()
            data = response.json()
            
            if not data:
                print(f"No location data found for driver {driver_num} in the specified time range.")
                continue
            
            with open(cache_file, "w") as f:
                json.dump(data, f)
            print(f"Fetched and cached data for driver {driver_num} to {cache_file}")
            time.sleep(0.4)
        
        location_data_per_driver[driver_num] = data
        
    return location_data_per_driver


#Interpolate data
def build_interpolated_data(location_data_per_driver: dict, 
                            lap_start_ts, 
                            circuit_name: str,
                            interval: float = 0.25
                            ) -> tuple:
    rotation_key = CIRCUIT_ROTATION.get(circuit_name, "none")
    rotation_transform = ROTATION_TRANSFORMS.get(rotation_key, ROTATION_TRANSFORMS["none"])
    
    for driver_num, raw_data in location_data_per_driver.items():
        df = pd.DataFrame(raw_data)
        
        df["date"] = pd.to_datetime(df["date"])
        df["t_sec"] = (df["date"] - lap_start_ts).dt.total_seconds()
        df["x_rot"], df["y_rot"] = rotation_transform(df["x"], df["y"])
        
        location_data_per_driver[driver_num] = df
    
    t_start = max(df["t_sec"].min() for df in location_data_per_driver.values())
    t_end = min(df["t_sec"].max() for df in location_data_per_driver.values())
    t_common = np.arange(t_start, t_end, interval)
    
    interpolated = {}
    for driver_num, df in location_data_per_driver.items():
        interp_x = interp1d(df["t_sec"], df["x_rot"], kind="linear")
        interp_y = interp1d(df["t_sec"], df["y_rot"], kind="linear")
        
        interpolated[driver_num] = {
            "x": interp_x(t_common),
            "y": interp_y(t_common),
        }
    
    return interpolated, t_common


#build figure 
def build_figure(
    interpolated: dict,
    t_common, 
    location_data_per_driver: dict,
    drivers: list, 
    session: dict, 
    chosen_lap: dict,
    ) -> go.Figure:
    
    #Driver metadata
    driver_colors = {}
    for d in drivers:
        driver_num = d["driver_number"]
        team_name = d["team_name"]
        
        if driver_num in location_data_per_driver:
            driver_colors[driver_num] = TEAM_COLORS.get(team_name, "white")
    
    driver_names = {}
    for d in drivers: 
        driver_num = d["driver_number"]
        acronym = d.get("name_acronym", str(driver_num))
        driver_names[driver_num] = acronym
            
    #Track outline
    ref_driver = list(location_data_per_driver.keys())[0]
    ref_df = location_data_per_driver[ref_driver].copy()
    
    #filtering out GPS outliers
    x_low, x_high = ref_df["x_rot"].quantile([0.02, 0.98])
    y_low, y_high = ref_df["y_rot"].quantile([0.02, 0.98])
    
    track_df = ref_df[
        (ref_df["x_rot"].between(x_low, x_high)) &
        (ref_df["y_rot"].between(y_low, y_high))
    ].sort_values("date").reset_index(drop=True)
    
    track_trace = go.Scatter(
        x=track_df["x_rot"],
        y=track_df["y_rot"],
        mode="lines",
        line=dict(color="lightgray", width=2),
        name="Track",
    )
    
    #we forgot bounding box for x and y axes
    min_x = track_df["x_rot"].min()
    max_x = track_df["x_rot"].max()
    min_y = track_df["y_rot"].min()
    max_y = track_df["y_rot"].max()
    
    # "cars" trace
    car_trace = [
        go.Scatter(
            x=[interpolated[driver_num]["x"][0]],
            y=[interpolated[driver_num]["y"][0]],
            mode="markers",
            marker=dict(size=14, color=driver_colors.get(driver_num, "white")),
            name=driver_names.get(driver_num, str(driver_num)),
        )
        for driver_num in location_data_per_driver
    ]
    
    #Frame
    car_trace_indices = list(range(1, len(location_data_per_driver) + 1))
    
    frames = [
        go.Frame(
            data=[
                go.Scatter(
                    x=[interpolated[driver_num]["x"][i]],
                    y=[interpolated[driver_num]["y"][i]],
                )   
                for driver_num in location_data_per_driver
            ],
            traces=car_trace_indices,
            name=str(i),
        )
        for i in range(len(t_common))
    ]
    
    #title text
    race_date = datetime.fromisoformat(session["date_start"]).strftime("%d %b %Y")
    title_text = (
        f"{session['country_name']} Grand Prix {race_date} - "
        f"{session['circuit_short_name']} | Lap {chosen_lap['lap_number']}"
    )
    
    #assembling figure
    fig_anim = go.Figure(
        data=[track_trace] + car_trace,
        frames=frames,
    )
    
    fig_anim.update_layout(
        title=dict(
            text=title_text,
            font=dict(size=20, color="white"),
            x=0.01,
            xanchor="left",
        ),
        
        paper_bgcolor="black",
        plot_bgcolor="black",
        font=dict(color="white"),
        margin=dict(l=0, r=0, t=50, b=0),
        width=1260,
        height=600,
        
        xaxis=dict(
            range=[min_x - 500, max_x + 500],
            showgrid=False,
            zeroline=False,
            showticklabels=False,
        ),
        
        yaxis=dict(
            range=[min_y - 500, max_y + 500],
            showgrid=False,
            zeroline=False,
            showticklabels=False,
            scaleanchor="x",
            scaleratio=1,
        ),
        
        updatemenus=[
            dict(
                type="buttons",
                showactive=False,
                x=0.01,
                y=0.99,
                xanchor="left",
                yanchor="top",
                buttons=[
                    dict(
                        label="Play",
                        method="animate",
                        args=[
                            None,
                            {
                                "frame": {"duration": 50, "redraw": True},
                                "transition": {"duration": 0},
                                "fromcurrent": True,
                            },
                        ],
                    ),
                    dict(
                        label="Pause",
                        method="animate",
                        args=[
                            [None],
                            {
                                "frame": {"duration": 0, "redraw": False},
                                "mode": "immediate",
                            },
                        ],
                    ),
                ],
                pad=dict(r=10, t=10),
                bgcolor="black",
                bordercolor="white",
                borderwidth=1,
                font=dict(color="white", size=13),
            )
        ],
    )
    
    return fig_anim
