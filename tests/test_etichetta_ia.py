"""Prove senza rete: esegui con  python tests/test_etichetta_ia.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import config
import instagram

calls = []


class R:
    status_code = 200

    def __init__(self, data):
        self.data = data

    def json(self):
        return self.data


def post(url, data=None, **kw):
    calls.append((url.rsplit("/", 1)[1], data))
    return R({"id": "1"})


instagram.requests.post = post
instagram.requests.get = lambda url, **kw: R({"status_code": "FINISHED", "is_ai_generated": True})
instagram.time.sleep = lambda s: None
assert config.AI_LABEL

for story in (False, True):
    instagram.publish_image("u", "c", story=story)
    instagram.publish_video("u", "c", story=story)
containers = [d for step, d in calls if step == "media"]
assert len(containers) == 4 and all(d["is_ai_generated"] == "true" for d in containers), containers
assert all("is_ai_generated" not in d for step, d in calls if step == "media_publish")

config.AI_LABEL = False
calls.clear()
instagram.publish_image("u")
assert "is_ai_generated" not in calls[0][1]
print("ok")
