"""Run independent model files concurrently, with one local inference worker."""

from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Event
from urllib.parse import urlparse


def run_models(models, job, hosted_workers=3):
    """Call job(model, stop_event) once per model; stop new requests on failure.

    Each job owns one output file. Hosted models share a bounded pool; local
    models run sequentially in a separate pool to avoid competing for memory.
    """
    if hosted_workers < 1:
        raise ValueError("hosted_workers must be positive")
    stop = Event()
    results = {}
    with ThreadPoolExecutor(max_workers=1) as local, ThreadPoolExecutor(
        max_workers=hosted_workers
    ) as hosted:
        futures = {}
        for model in models:
            pool = local if urlparse(model["base_url"]).hostname in (
                "localhost", "127.0.0.1", "::1"
            ) else hosted
            futures[pool.submit(job, model, stop)] = model["name"]
        try:
            for future in as_completed(futures):
                results[futures[future]] = future.result()
        except BaseException:
            stop.set()
            for future in futures:
                future.cancel()
            raise
    return results
