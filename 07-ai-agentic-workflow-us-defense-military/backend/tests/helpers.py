from tests.conftest import FE, WK


def new_opp_with_doc(client, title="T"):
    o = client.post("/api/opportunities", json={"title": title}, headers=FE).json()
    r = client.post(f"/api/opportunities/{o['id']}/documents", headers=FE,
                    files={"file": ("rfq.xlsx", b"fake-xlsx-" + title.encode(), "application/octet-stream")})
    assert r.status_code == 201, r.text
    return o["id"]


def claim(client, worker="w1", **kw):
    return client.post("/ai/jobs/claim", json={"workerId": worker, **kw}, headers=WK)
