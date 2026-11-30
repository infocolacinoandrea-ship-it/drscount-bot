"""Prove senza rete: esegui con  python tests/test_orari.py"""
import datetime as dt
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import config
import orari

config.MAX_PREVIEWS_PER_DAY, config.POST_START_HOUR, config.POST_END_HOUR = 4, 10, 21
config.JITTER_MINUTES, config.MIN_MINUTES_BETWEEN_POSTS = 50, 90


def mins(t):
    return int(t[:2]) * 60 + int(t[3:])


for seed in range(5000):
    m = [mins(t) for t in orari.day_slots(4, 10, 21, 50, random.Random(seed))]
    assert 600 <= m[0] and m[-1] <= 1245, m
    assert all(145 <= b - a <= 250 for a, b in zip(m, m[1:])), m

# giornata intera, un controllo ogni 10 minuti: 4 contenuti, uno per orario, tutti fra le 10 e le 21
for offset in range(10):
    s = {"daily": {}}
    now = dt.datetime(2026, 12, 1, 7, offset, tzinfo=orari.ROME)
    posted = []
    while now.hour < 23:
        if orari.may_publish(s, now):
            posted.append(now.strftime("%H:%M"))
            s["daily"]["2026-12-01"] = len(posted)
            s["last_post"] = now.astimezone(dt.timezone.utc).isoformat()
        now += dt.timedelta(minutes=10)
    assert len(posted) == 4, posted
    assert all(0 <= mins(p) - mins(t) < 10 for p, t in zip(posted, s["slots"]["times"])), (posted, s["slots"])
    assert "10:00" <= posted[0] and posted[-1] < "21:00", posted

# bot fermo fino alle 18: recupera uno alla volta, distanziati
s = {"daily": {}, "slots": {"date": "2026-12-01", "times": ["10:20", "13:40", "17:00", "20:10"]}}
now = dt.datetime(2026, 12, 1, 18, 0, tzinfo=orari.ROME)
assert orari.may_publish(s, now)
s["daily"]["2026-12-01"], s["last_post"] = 1, now.astimezone(dt.timezone.utc).isoformat()
assert not orari.may_publish(s, now + dt.timedelta(minutes=80))
assert orari.may_publish(s, now + dt.timedelta(minutes=90))
assert not orari.may_publish(s, now.replace(hour=21, minute=5))
print("ok")
