from collections import Counter
from threading import Event, Lock

from collapse.generate.scheduling import run_models


def test_local_and_hosted_jobs_overlap_with_separate_limits():
    models = [dict(name=f"local{i}", base_url="http://localhost:11434/v1") for i in range(2)]
    models += [dict(name=f"hosted{i}", base_url="https://example.com/v1") for i in range(5)]
    lock, gate = Lock(), Event()
    active, maximum, calls = Counter(), Counter(), Counter()

    def job(model, stop):
        kind = "local" if model["name"].startswith("local") else "hosted"
        with lock:
            calls[model["name"]] += 1
            active[kind] += 1
            maximum[kind] = max(maximum[kind], active[kind])
            if active["local"] == 1 and active["hosted"] == 3:
                gate.set()
        assert gate.wait(timeout=5), "local plus three hosted jobs must overlap"
        with lock:
            active[kind] -= 1
        return True

    assert all(run_models(models, job, hosted_workers=3).values())
    assert maximum == {"local": 1, "hosted": 3}
    assert calls == {model["name"]: 1 for model in models}
