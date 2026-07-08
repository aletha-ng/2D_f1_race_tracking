TEAM_COLORS = {
    "Red Bull Racing": "#3671C6",
    "Mercedes": "#27F4D2",
    "Ferrari": "#E8002D",
    "McLaren": "#FF8000",
    "Aston Martin": "#229971",
    "Alpine": "#FF87BC",
    "Williams": "#64C4FF",
    "AlphaTauri": "#6692FF",
    "Alfa Romeo": "#C92D4B",
    "Haas F1 Team": "#B6BABD",
}

CIRCUIT_ROTATION = {
    "Spa-Francorchamps": "ccw",
}

ROTATION_TRANSFORMS = {
    "ccw": lambda x, y: (-y, x),
    "cw": lambda x, y: (y, -x),
    "180": lambda x, y: (-x, -y),
    "none": lambda x, y: (x, y),
}