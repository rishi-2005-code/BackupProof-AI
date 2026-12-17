"""Host-side forecast monitor. No cloud writes, patient data or LLM calls."""
from copy import deepcopy
from datetime import datetime, timezone
from threading import Lock, Event, Thread
import time
from backend.engine.advanced import Assessment, demo_plan, weather_signals, assess
from backend.engine.winter import CITIES
from backend.engine.alert_intelligence import build_alerts

INTERVAL = 300
STALE_AFTER = 900
THRESHOLD = 70

def utcnow():
    return datetime.now(timezone.utc)

def summarize(city, signals, now):
    # The same solver as the interactive dashboard; no simulated feed fallback.
    body = Assessment(plan=demo_plan(), signals=signals, failures=[])
    result = assess(body)
    points = []
    for before, after, signal in zip(result["baseline"]["timeline"], result["improved"]["timeline"], signals):
        if before["demand"] <= 0:
            continue
        points.append({"time": before["time"],
                       "baseline": round(100*before["covered"]/before["demand"], 2),
                       "optimized": round(100*after["covered"]/after["demand"], 2),
                       "visibility_m": signal.visibility_m, "temperature_c": signal.temperature_c,
                       "us_aqi": signal.us_aqi})
    missing = {field: sum(getattr(s,field) is None for s in signals)
               for field in ("visibility_m","temperature_c","us_aqi")}
    alerts = [p for p in points if p["baseline"] < THRESHOLD]
    return {"city": city, "city_name": CITIES[city]["name"], "retrieved_at": now.isoformat(),
            "forecast_start": signals[0].time.isoformat(), "forecast_end": signals[-1].time.isoformat(),
            "source": "Open-Meteo / CAMS model forecasts", "missing_hours": missing,
            "baseline": result["baseline"]["coverage"], "optimized": result["improved"]["coverage"],
            "stressed_optimized": result["selected"]["stress_coverage"],
            "budget": body.budget, "cost": result["selected"]["cost"],
            "actions": [a.label for a in body.plan.actions if a.id in result["selected"]["ids"]],
            "points": points, "risk_hours": len(alerts),
            "next_risk": alerts[0]["time"] if alerts else None,
            "severity": "elevated" if alerts else "no_threshold_breach",
            "threshold": THRESHOLD, "data_type": "forecast_driven_capacity_model",
            "limitation": "Illustrative facility capacities and uncalibrated planning rules; not an official alert or clinical prediction."}

class LiveMonitor:
    def __init__(self, fetch=weather_signals, clock=utcnow):
        self.fetch, self.clock = fetch, clock
        self.lock = Lock()
        self.refresh_lock = Lock()
        self.stop_event = Event()
        self.thread = None
        self.states = {}
        self.events = []

    def refresh(self, city):
        if city not in CITIES:
            raise ValueError("Unknown city")
        with self.refresh_lock:
            try:
                signals = self.fetch(city)
                snapshot = summarize(city, signals, self.clock())
            except Exception:
                # Retain last successful result but never mark it fresh.
                with self.lock:
                    prior = self.states.get(city, {})
                    self.states[city] = {**prior, "error": "Forecast or model unavailable",
                                         "attempted_at": self.clock().isoformat()}
                return
            with self.lock:
                prior = self.states.get(city, {}).get("snapshot")
                # Record transitions, not repetitive alerts for each poll.
                if prior is None or prior["severity"] != snapshot["severity"]:
                    if prior is not None or snapshot["severity"] == "elevated":
                        self.events.insert(0, {"city":city, "time":snapshot["retrieved_at"],
                            "severity":snapshot["severity"], "risk_hours":snapshot["risk_hours"],
                            "next_risk":snapshot["next_risk"]})
                        self.events = self.events[:100]
                self.states[city] = {"snapshot":snapshot, "error":None,
                                     "attempted_at":snapshot["retrieved_at"]}

    def snapshot(self, city):
        with self.lock:
            state = deepcopy(self.states.get(city, {}))
            events = [e.copy() for e in self.events if e["city"] == city][:12]
            running = bool(self.thread and self.thread.is_alive())
        data = state.get("snapshot")
        age = max(0, int((self.clock()-datetime.fromisoformat(data["retrieved_at"])).total_seconds())) if data else None
        status = ("stale" if state.get("error") or age >= STALE_AFTER else "available") if data else ("unavailable" if state.get("error") else "waiting")
        return {"city":city, "status":status, "worker_running":running,
                "age_seconds":age, "refresh_interval_seconds":INTERVAL,
                "attempted_at":state.get("attempted_at"), "snapshot":data,
                "history":events, "error":state.get("error"),
                "alert_intelligence":build_alerts(city,data,status,self.clock())}

    def _loop(self):
        while not self.stop_event.is_set():
            started = time.monotonic()
            for city in CITIES:
                if self.stop_event.is_set():
                    return
                self.refresh(city)
            self.stop_event.wait(max(1, INTERVAL-(time.monotonic()-started)))

    def start(self):
        with self.lock:
            if self.thread and self.thread.is_alive():
                return
            self.stop_event.clear()
            self.thread = Thread(target=self._loop, name="backupproof-live-monitor", daemon=True)
            self.thread.start()

    def stop(self):
        self.stop_event.set()
        if self.thread:
            self.thread.join(timeout=1)

monitor = LiveMonitor()
