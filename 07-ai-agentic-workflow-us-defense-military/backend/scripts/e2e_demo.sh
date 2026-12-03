#!/usr/bin/env bash
# End-to-end demo with EXAMPLE data: Client Requirement -> AI extraction -> human review -> Digital Prospectus
# -> human Gate A decision -> hand-off. Needs the API on :8000, the mock MCP on :8001 and an AI agent worker
# (docker compose up starts all three). For a non-Docker run, DEMO_RUN_WORKER=1 runs the worker inline.
#   BASE=http://localhost:8000 ./scripts/e2e_demo.sh
set -euo pipefail
cd "$(dirname "$0")/.."
BASE="${BASE:-http://localhost:8000}"
FE=(-H "X-API-Key: ${FRONTEND_API_KEY:-dev-frontend-key}" -H "X-User: operator@example.com")
REV=(-H "X-API-Key: ${FRONTEND_API_KEY:-dev-frontend-key}" -H "X-User: reviewer@example.com")
RFQ=examples/REQ-US-DEF-2026-EXAMPLE/client_requirement.EXAMPLE.txt
PY="${PYTHON:-python3}"
j() { "$PY" -c "import sys,json; d=json.load(sys.stdin); print($1)"; }
step() { printf "\n\033[1;36m== %s\033[0m\n" "$1"; }
code() { curl -s -o /dev/null -w "%{http_code}" "$@"; }

wait_job() {  # poll the job until done/failed (the AI agent works asynchronously)
  local id=$1
  [[ "${DEMO_RUN_WORKER:-0}" == "1" ]] && "$PY" -m worker.agent_worker --once >/dev/null 2>&1 || true
  for _ in $(seq 1 60); do
    s=$(curl -s "${FE[@]}" "$BASE/api/jobs/$id" | j 'd["status"]')
    [[ "$s" == "done" || "$s" == "failed" ]] && { echo "job $id -> $s"; return; }
    sleep 1
  done
  echo "job $id still $s after 60s - is the worker running? (docker compose up / DEMO_RUN_WORKER=1)"; exit 1
}

step "0. Health"
curl -s "$BASE/health"; echo
step "1. Operator opens a Client Requirement (status: intake)"
OID=$(curl -s "${FE[@]}" -H 'Content-Type: application/json' -X POST "$BASE/api/opportunities" \
  -d '{"title":"EXAMPLE - Example Defense Client demand request (3 NSNs)","client":"Example Defense Client"}' | j 'd["id"]')
echo "opportunity id=$OID"
step "2. Upload the source package (sha256 fingerprinted)"
curl -s "${FE[@]}" -X POST "$BASE/api/opportunities/$OID/documents" -F "file=@$RFQ" | j '"%s sha256=%s..." % (d["filename"], d["sha256"][:16])'
step "3. 'Extract with AI' -> Doc-Extraction job queued (status: extracting)"
JID=$(curl -s "${FE[@]}" -X POST "$BASE/api/opportunities/$OID/extract" | j 'd["jobId"]')
wait_job "$JID"
step "4. AI agent posted the 25-field Opportunity Draft (status: in_review)"
curl -s "${FE[@]}" "$BASE/api/opportunities/$OID" | j '"status=%s rfq=%s lines=%s" % (d["status"], d["draft"]["RFQ Number"], [(l["nsn"], l["part_number"], l["quantity"]) for l in d["lines"]])'
step "5. Contract gate: a draft missing 'Client' is rejected"
echo "HTTP $(code "${FE[@]}" -H 'Content-Type: application/json' -X PUT "$BASE/api/opportunities/$OID/draft" -d '{"draft":{"RFQ Number":"x"}}') (expect 422)"
step "6. Status guard: a decision before the prospectus is refused"
echo "HTTP $(code "${REV[@]}" -H 'Content-Type: application/json' -X POST "$BASE/api/opportunities/$OID/decision" -d '{"decision":"pass"}') (expect 409)"
step "7. Human confirms the draft (status: gate_a_queue)"
curl -s "${FE[@]}" -X POST "$BASE/api/opportunities/$OID/confirm" | j '"status=%s" % d["status"]'
step "8. Generate Digital Prospectus -> AI agent + Client MCP (status: prospectus_running)"
PJ=$(curl -s "${FE[@]}" -X POST "$BASE/api/opportunities/$OID/prospectus" | j 'd["jobId"]')
wait_job "$PJ"
step "9. 23-key Digital Prospectus validated and attached (status: gate_a_queue)"
curl -s "${FE[@]}" "$BASE/api/opportunities/$OID" | j '"band=%s coverage=%s%%\naction=%s\nsignals=%d questions=%d contract keys=%d/23" % (d["prospectus"]["band"], d["prospectus"]["metricsUsed"]["evidenceCoveragePercentage"], d["prospectus"]["recommendedAction"], len(d["prospectus"]["signals"]), len(d["prospectus"]["humanReviewQuestions"]), sum(k in d["prospectus"] for k in "overallScore band confidence calculationMethod evidenceStatus recommendedAction rationale signals metricsUsed metricsExcludedAsUnavailable knownSources newSources kpiSnapshot supplierOverview supplierPerformance scoredSuppliers nsnScores topPartsByValue winVsBid dataGaps humanReviewQuestions programId digitalProspect".split()))'
step "10. HUMAN Gate A decision (AI is advisory only)"
curl -s "${REV[@]}" -H 'Content-Type: application/json' -X POST "$BASE/api/opportunities/$OID/decision" \
  -d '{"decision":"pass","notes":"EXAMPLE: best tender x best onboarded supplier confirmed"}' | j '"status=%s by=%s" % (d["status"], d["decisions"][-1]["decided_by"])'
step "11. Hand off to the Client system of record (status: handed_off)"
curl -s "${FE[@]}" -X POST "$BASE/api/opportunities/$OID/handoff" | j '"status=%s" % d["status"]'
step "12. Audit trail"
curl -s "${FE[@]}" "$BASE/api/audit?entity=opportunity&entity_id=$OID" | j '"\n".join("%s  %-14s %s" % (a["at"][11:19], a["actor"][:14], a["action"]) for a in reversed(d))'
printf "\n\033[1;32mDemo complete: intake -> extracting -> in_review -> gate_a_queue -> prospectus_running -> gate_a_queue -> decided -> handed_off\033[0m\n"
