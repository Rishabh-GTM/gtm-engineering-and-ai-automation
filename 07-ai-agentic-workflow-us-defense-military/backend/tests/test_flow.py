from app.examples import example_draft, example_prospectus
from tests.conftest import FE, WK
from tests.helpers import new_opp_with_doc, claim


def submit(client, j, output, worker="w1"):
    return client.post(f"/ai/jobs/{j['jobId']}/result", headers=WK,
                       json={"workerId": worker, "idempotencyKey": j["idempotencyKey"], "output": output})


def status(client, oid):
    return client.get(f"/api/opportunities/{oid}", headers=FE).json()["status"]


def test_full_happy_path(client):
    oid = new_opp_with_doc(client)
    assert status(client, oid) == "intake"
    client.post(f"/api/opportunities/{oid}/extract", headers=FE)
    assert status(client, oid) == "extracting"
    j = claim(client).json()
    assert j["type"] == "extract" and j["payload"]["documents"][0]["signedUrl"].endswith("/download")
    dl = client.get(f"/ai/documents/{j['payload']['documents'][0]['id']}/download", headers=WK)
    assert dl.content.startswith(b"fake-xlsx")
    assert submit(client, j, example_draft()).status_code == 200
    assert submit(client, j, example_draft()).json()["duplicate"] is True  # idempotent resubmit
    o = client.get(f"/api/opportunities/{oid}", headers=FE).json()
    assert o["status"] == "in_review" and len(o["lines"]) == 3
    client.post(f"/api/opportunities/{oid}/confirm", headers=FE)
    assert status(client, oid) == "gate_a_queue"
    assert client.post(f"/api/opportunities/{oid}/decision", headers=FE, json={"decision": "pass"}).status_code == 409
    client.post(f"/api/opportunities/{oid}/prospectus", headers=FE)
    assert status(client, oid) == "prospectus_running"
    pj = claim(client, types=["prospectus"]).json()
    assert pj["payload"]["opportunityGateAId"] == oid and len(pj["payload"]["nsn_part_number_pairs"]) == 3
    assert submit(client, pj, example_prospectus()).status_code == 200
    assert status(client, oid) == "gate_a_queue"
    assert client.get("/api/queue", headers=FE).json()[0]["band"] == "Pursue"
    r = client.post(f"/api/opportunities/{oid}/decision", headers=FE, json={"decision": "partial", "notes": "ok"})
    assert r.json()["status"] == "decided" and r.json()["decisions"][0]["decided_by"] == "reviewer@example.com"
    assert client.post(f"/api/opportunities/{oid}/handoff", headers=FE).json()["status"] == "handed_off"
    actions = [a["action"] for a in client.get("/api/audit", headers=FE).json()]
    assert {"document_uploaded", "job_claimed", "job_done", "status_change"} <= set(actions)


def test_invalid_result_counts_attempt_and_requeues(client):
    oid = new_opp_with_doc(client)
    client.post(f"/api/opportunities/{oid}/extract", headers=FE)
    j = claim(client).json()
    bad = example_draft(); bad.pop("Client")
    r = submit(client, j, bad)
    assert r.status_code == 422 and r.json()["detail"]["jobStatus"] == "queued"
    assert status(client, oid) == "extracting"
    j2 = claim(client, "w2").json()
    assert j2["attempt"] == 2


def test_illegal_transitions(client):
    oid = new_opp_with_doc(client)
    assert client.post(f"/api/opportunities/{oid}/confirm", headers=FE).status_code == 409   # no draft
    assert client.post(f"/api/opportunities/{oid}/prospectus", headers=FE).status_code == 409  # no lines
    assert client.post(f"/api/opportunities/{oid}/handoff", headers=FE).status_code == 409
    assert client.post(f"/api/opportunities/{oid}/reopen", headers=FE).status_code == 409


def test_transition_table():
    import pytest
    from fastapi import HTTPException
    from app.workflow import transition, TRANSITIONS, STATUSES

    class O:
        id = 1
    class DB:
        def add(self, x): pass
    for s in STATUSES:
        for t in STATUSES:
            o = O(); o.status = s
            if t in TRANSITIONS[s]:
                transition(DB(), o, t, "x"); assert o.status == t
            else:
                with pytest.raises(HTTPException):
                    transition(DB(), o, t, "x")
