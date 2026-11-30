"""Orari di Instagram: i contenuti del giorno fra le 10 e le 21 (ora italiana), a distanza regolare
ma con minuti sempre diversi. Gli orari si estraggono una volta al giorno e restano in state.json ("slots")."""
from __future__ import annotations

import datetime as dt
import random
from zoneinfo import ZoneInfo

import config

ROME = ZoneInfo("Europe/Rome")
MARGINE = 15   # l'ultimo orario cade almeno 15 minuti prima della chiusura (il canale si controlla ogni 10)


def day_slots(n: int, start_hour: int, end_hour: int, jitter: int, rng=random) -> list[str]:
    """n orari "HH:MM": punti di partenza equidistanti, ognuno spostato in avanti di 0..jitter minuti."""
    if n <= 0:
        return []
    first, last = start_hour * 60, end_hour * 60 - MARGINE
    jitter = min(jitter, last - first) if n > 1 else last - first
    step = (last - first - jitter) / (n - 1) if n > 1 else 0
    minutes = [first + int(i * step) + rng.randint(0, jitter) for i in range(n)]
    return [f"{m // 60:02d}:{m % 60:02d}" for m in minutes]


def todays_slots(s: dict, now: dt.datetime) -> list[str]:
    day = now.date().isoformat()
    plan = s.get("slots") or {}
    if plan.get("date") != day or len(plan.get("times", [])) != config.MAX_PREVIEWS_PER_DAY:
        plan = {"date": day, "times": day_slots(config.MAX_PREVIEWS_PER_DAY, config.POST_START_HOUR,
                                                config.POST_END_HOUR, config.JITTER_MINUTES)}
        s["slots"] = plan
        print(f"orari Instagram di oggi: {', '.join(plan['times'])}")
    return plan["times"]


def may_publish(s: dict, now: dt.datetime) -> bool:
    """Sì se è scattato un orario di oggi non ancora usato. Gli orari persi si recuperano uno alla volta,
    mai più vicini della pausa minima."""
    slots = todays_slots(s, now)
    if not config.POST_START_HOUR <= now.hour < config.POST_END_HOUR:
        return False
    due = sum(t <= now.strftime("%H:%M") for t in slots)
    if s["daily"].get(now.date().isoformat(), 0) >= due:
        return False
    last = s.get("last_post")
    return not last or now - dt.datetime.fromisoformat(last) >= dt.timedelta(minutes=config.MIN_MINUTES_BETWEEN_POSTS)
