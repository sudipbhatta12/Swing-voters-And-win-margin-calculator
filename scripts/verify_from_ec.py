#!/usr/bin/env python3
"""
Fast EC voterlist verification — 15 parallel workers, all districts at once.
"""
import requests
import json
import os
import time
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import Lock, Semaphore
import sys

BASE_URL = "https://voterlist.election.gov.np"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "X-Requested-With": "XMLHttpRequest",
    "Origin": BASE_URL,
    "Referer": f"{BASE_URL}/",
}

# Rate limiter: max 15 concurrent requests
sem = Semaphore(15)
print_lock = Lock()
counter = {'done': 0, 'total': 0}

def get_options(payload, retries=2):
    with sem:
        for attempt in range(retries + 1):
            try:
                resp = requests.post(f"{BASE_URL}/index_process.php", data=payload, 
                                   headers=HEADERS, timeout=15)
                resp.encoding = "utf-8"
                data = resp.json()
                if data.get("status") != "1":
                    return []
                soup = BeautifulSoup(data["result"], "html.parser")
                return [(opt.get("value"), opt.text.strip()) for opt in soup.find_all("option") if opt.get("value")]
            except:
                if attempt < retries:
                    time.sleep(0.5)
        return []

def fetch_district(province, dist_val, dist_name):
    """Fetch all munis + ward counts for one district."""
    munis = get_options({"district": dist_val, "list_type": "vdc"})
    result = {}
    for mun_val, mun_name in munis:
        wards = get_options({"vdc": mun_val, "list_type": "ward"})
        result[mun_name] = {
            'ward_count': len(wards),
            'wards': [w_name for _, w_name in wards]
        }
    
    counter['done'] += 1
    total_wards = sum(m['ward_count'] for m in result.values())
    with print_lock:
        print(f"  [{counter['done']}/{counter['total']}] {dist_name}: {len(munis)} munis, {total_wards} wards")
        sys.stdout.flush()
    
    return province, dist_name, result

# ── Collect ALL districts from ALL provinces first ──
print("=== FAST EC VERIFICATION (15 parallel workers) ===\n")
print("Collecting all districts...")

all_districts = []  # [(province, dist_val, dist_name)]
for p in range(1, 8):
    dists = get_options({"state": str(p), "list_type": "district"})
    for dv, dn in dists:
        all_districts.append((str(p), dv, dn))
    print(f"  Province {p}: {len(dists)} districts")

counter['total'] = len(all_districts)
print(f"\nTotal: {len(all_districts)} districts. Fetching all in parallel...\n")

# ── Process ALL districts in parallel ──
ec_data = {}
start = time.time()

with ThreadPoolExecutor(max_workers=15) as executor:
    futures = [executor.submit(fetch_district, p, dv, dn) for p, dv, dn in all_districts]
    for f in as_completed(futures):
        try:
            province, dist_name, result = f.result()
            ec_data[dist_name] = result
        except Exception as e:
            print(f"  ERROR: {e}")

elapsed = time.time() - start
total_munis = sum(len(m) for m in ec_data.values())
total_wards = sum(m['ward_count'] for d in ec_data.values() for m in d.values())

print(f"\nDone in {elapsed:.0f}s ({elapsed/60:.1f} min)")
print(f"Districts: {len(ec_data)}, Municipalities: {total_munis}, Wards: {total_wards}")

# Save
out = os.path.join(SCRIPT_DIR, 'ec_municipality_data.json')
with open(out, 'w', encoding='utf-8') as f:
    json.dump(ec_data, f, ensure_ascii=False, indent=2)
print(f"Saved to {out}")
