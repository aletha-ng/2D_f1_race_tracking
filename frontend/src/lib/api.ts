const API_BASE = process.env.NEXT_PUBLIC_API_BASE || 'http://127.0.0.1:8000';

// ── Types ─────────────────────────────────────────────────────────────────────

export interface Lap{
    lap_number: number;
    lap_duration: number;
    date_start: string;
}

export interface SessionInfo{
    session_key: number;
    country_name: string;
    circuit_short_name: string;
    date_start: string;
    year: number;
    laps: Lap[];
}

export interface ReplayResponse{
    figure: string;
}

// ── API Functions ─────────────────────────────────────────────────────────────

export async function fetchSessionInfo(
    country: string,
    sessionName: string,
    year: number
): Promise<SessionInfo> {
    const params = new URLSearchParams({
        country: country,
        session_name: sessionName,
        year: year.toString(),
    });

    const response = await fetch(`${API_BASE}/api/sessions?${params}`);

    if(!response.ok){
        const error = await response.json();
        throw new Error(error.detail || "Failed to fetch session info");
    }

    return response.json();
}

export async function fetchReplay(
    sessionKey: number,
    lapNumber: number,
    interval: number = 0.25
): Promise<ReplayResponse> {
    const params = new URLSearchParams({
        session_key: sessionKey.toString(),
        lap_number: lapNumber.toString(),
        interval: interval.toString(),
    });

    const response = await fetch(`${API_BASE}/api/replay?${params}`);

    if(!response.ok){
        const error = await response.json();
        throw new Error(error.detail || "Failed to fetch replay data");
    }

    return response.json();
}