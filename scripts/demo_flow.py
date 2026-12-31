import os, requests

BASE = os.getenv("RSI_API", "http://localhost:8000/api/v1")

def main():
    task = requests.post(f"{BASE}/tasks", json={
        "name": "Demo: General Research Task",
        "description": "Demonstrate the RSI control loop",
        "task_type": "general_research"
    }, timeout=30).json()
    print("TASK", task)

    run = requests.post(f"{BASE}/tasks/{task['id']}/execute", json={
        "input_payload": {"question": "Explain a sample technical topic"},
        "asset_snapshot": {
            "agent": "demo-agent@1.0",
            "skills": ["research-skill@1.0"],
            "knowledge": ["demo-kb@1.0"],
            "model": "mock-model@1.0"
        }
    }, timeout=30).json()
    print("BASELINE", run)

    exp = requests.post(f"{BASE}/experiments", json={
        "task_id": task["id"],
        "baseline_execution_id": run["execution_id"],
        "hypothesis": "Adding a structured evidence-check skill improves quality",
        "optimization_scope": ["skill"]
    }, timeout=30).json()
    print("EXPERIMENT", exp)

    candidate = requests.post(f"{BASE}/experiments/{exp['id']}/candidates", json={
        "candidate_type": "skill",
        "change_summary": "Candidate skill v2 adds evidence verification and completeness checks"
    }, timeout=30).json()
    print("CANDIDATE", candidate)

    pending = requests.get(f"{BASE}/approvals/pending", timeout=30).json()
    print("PENDING APPROVALS", pending)

    cid = candidate["id"]
    approval = requests.post(f"{BASE}/candidates/{cid}/approval", json={
        "reviewer": "local-admin",
        "decision": "approved",
        "comment": "Approved for demo only; replace synthetic evaluator before production."
    }, timeout=30).json()
    print("APPROVAL", approval)

    promoted = requests.post(f"{BASE}/candidates/{cid}/promote", timeout=30).json()
    print("PROMOTED", promoted)

if __name__ == "__main__":
    main()
