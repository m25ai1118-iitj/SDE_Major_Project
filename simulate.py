# simulate.py - simple load and timing script
import requests
import time
import csv
from concurrent.futures import ThreadPoolExecutor

API_BASE = "http://localhost:8000"

def create_and_wait(i):
    payload = {"user_name": f"user_{i}", "topic": "math", "num_questions": 6}
    t0 = time.time()
    try:
        r = requests.post(f"{API_BASE}/start-session", json=payload, timeout=10)
        r.raise_for_status()
        data = r.json()
        sid = data["session_id"]
        pending = data.get("questions_pending", False)
        # poll until questions present
        q = []
        attempts = 0
        while attempts < 30:
            qr = requests.get(f"{API_BASE}/session/{sid}", timeout=5)
            qr.raise_for_status()
            q = qr.json()
            if q and len(q) >= 6:
                break
            time.sleep(0.5)
            attempts += 1
        t1 = time.time()
        return {"i": i, "session": sid, "time": t1-t0, "questions": len(q)}
    except Exception as e:
        return {"i": i, "error": str(e)}

def run(n=10, outfile="sim_results.csv"):
    results = []
    with ThreadPoolExecutor(max_workers=10) as ex:
        futures = [ex.submit(create_and_wait, i) for i in range(n)]
        for f in futures:
            results.append(f.result())
    # write csv
    keys = ["i","session","time","questions","error"]
    with open(outfile, "w", newline="") as cf:
        writer = csv.DictWriter(cf, fieldnames=keys)
        writer.writeheader()
        for r in results:
            writer.writerow({k: r.get(k, "") for k in keys})
    print("Wrote", outfile)
    for r in results:
        print(r)

if __name__ == "__main__":
    run(20)