"""Opt-in single visits. Print only host, status and aggregate counts."""
from fastapi.testclient import TestClient
from auditor.app import app

if __name__ == "__main__":
    with TestClient(app) as client:
        for host in ("www.realestate.com.au", "www.abc.net.au", "www.officeworks.com.au",
                     "www.oaic.gov.au", "www.australia.gov.au"):
            response = client.post("/audit", json={"url": "https://"+host+"/"})
            data = response.json()
            policy = data.get("policy", {})
            print(host, response.status_code, data.get("detail") or policy.get("error") or policy.get("status"),
                  len(policy.get("text", "")), data.get("partial", False), flush=True)
