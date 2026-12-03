import threading
from concurrent.futures import ThreadPoolExecutor
from sqlalchemy import text
from app.db import SessionLocal
from app import queue
from tests.conftest import FE, WK
from tests.helpers import new_opp_with_doc, claim


def make_jobs(client, n):
    ids = []
    for i in range(n):
        oid = new_opp_with_doc(client, f"opp{i}")
        ids.append(client.post(f"/api/opportunities/{oid}/extract", headers=FE).json()["jobId"])
    return ids


def test_20_parallel_claims_no_double_claim(client):
    job_ids = make_jobs(client, 20)
    barrier = threading.Barrier(30)

    def worker(i):
        db = SessionLocal()
        try:
            barrier.wait()
            j = queue.claim(db, f"w{i}", None, 600)
            return j.id if j else None
        finally:
            db.close()

    with ThreadPoolExecutor(30) as ex:  # 30 workers racing for 20 jobs
        got = list(ex.map(worker, range(30)))
    claimed = [g for g in got if g]
    assert len(claimed) == 20 and len(set(claimed)) == 20
    assert sorted(claimed) == sorted(job_ids)
    assert got.count(None) == 10


def test_20_parallel_claims_over_http(client):
    make_jobs(client, 20)
    with ThreadPoolExecutor(20) as ex:
        rs = list(ex.map(lambda i: claim(client, f"h{i}"), range(20)))
    ids = [r.json()["jobId"] for r in rs if r.status_code == 200]
    assert len(ids) == 20 == len(set(ids))
    assert claim(client).status_code == 204


def test_idempotent_enqueue(client):
    oid = new_opp_with_doc(client)
    j1 = client.post(f"/api/opportunities/{oid}/extract", headers=FE).json()["jobId"]
    # second click is blocked by status machine (already extracting)
    assert client.post(f"/api/opportunities/{oid}/extract", headers=FE).status_code == 409
    db = SessionLocal()
    assert db.execute(text("select count(*) from jobs")).scalar() == 1
    db.close()
    assert j1


def test_lease_expiry_reclaim_and_max_attempts(client):
    oid = new_opp_with_doc(client)
    jid = client.post(f"/api/opportunities/{oid}/extract", headers=FE).json()["jobId"]
    for attempt in range(1, 4):
        r = claim(client, f"w{attempt}")
        assert r.status_code == 200 and r.json()["jobId"] == jid and r.json()["attempt"] == attempt
        assert claim(client, "other").status_code == 204  # still leased
        db = SessionLocal()
        db.execute(text("update jobs set locked_until = now() - interval '1 second'"))
        db.commit(); db.close()
    assert claim(client).status_code == 204  # third lease expired -> failed
    j = client.get(f"/api/jobs/{jid}", headers=FE).json()
    assert j["status"] == "failed" and j["error"] == "lease_expired_max_attempts"
    assert client.get(f"/api/opportunities/{oid}", headers=FE).json()["status"] == "intake"


def test_stale_worker_cannot_submit(client):
    oid = new_opp_with_doc(client)
    client.post(f"/api/opportunities/{oid}/extract", headers=FE)
    j = claim(client, "slow").json()
    db = SessionLocal()
    db.execute(text("update jobs set locked_until = now() - interval '1 second'")); db.commit(); db.close()
    claim(client, "fast")
    r = client.post(f"/ai/jobs/{j['jobId']}/fail", headers=WK,
                    json={"workerId": "slow", "idempotencyKey": j["idempotencyKey"], "error": "x"})
    assert r.status_code == 409


def test_fail_non_retryable(client):
    oid = new_opp_with_doc(client)
    client.post(f"/api/opportunities/{oid}/extract", headers=FE)
    j = claim(client).json()
    r = client.post(f"/ai/jobs/{j['jobId']}/fail", headers=WK, json={"workerId": "w1",
                    "idempotencyKey": j["idempotencyKey"], "error": "source_unreadable", "retryable": False})
    assert r.json()["status"] == "failed"
    assert claim(client).status_code == 204


def test_fail_retryable_requeues(client):
    oid = new_opp_with_doc(client)
    client.post(f"/api/opportunities/{oid}/extract", headers=FE)
    j = claim(client).json()
    client.post(f"/ai/jobs/{j['jobId']}/fail", headers=WK, json={"workerId": "w1",
                "idempotencyKey": j["idempotencyKey"], "error": "timeout"})
    r = claim(client, "w2")
    assert r.status_code == 200 and r.json()["attempt"] == 2


def test_auth_keys_are_separate(client):
    assert client.post("/ai/jobs/claim", json={"workerId": "x"}, headers=FE).status_code == 401
    assert client.get("/api/opportunities", headers=WK).status_code == 401
    assert client.get("/api/opportunities").status_code == 401
