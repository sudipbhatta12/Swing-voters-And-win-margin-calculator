#!/usr/bin/env python3
"""
Nepal Census 2078 (2021) — Ward-Level Data Extractor
=====================================================
Downloads ALL ward-level census data from the NSO Data Portal
(data.nsonepal.gov.np) via the CKAN datastore_search API.

Each resource has ~6,744 records (one per ward in Nepal).

Sources:
  API Docs:  https://data.nsonepal.gov.np/assets/User_Manual_Documentation-CBS_Data_Portal_users.pdf
  Base URL:  https://data.nsonepal.gov.np/api/3/action/datastore_search
  Ward data: https://data.nsonepal.gov.np/dataset/ward

Usage:
  python download_census_api.py           # download all ward datasets
  python download_census_api.py --verify  # verify existing downloads
"""

import csv
import json
import os
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# ─── CONFIG ──────────────────────────────────────────────────────────────────
API_BASE = "https://data.nsonepal.gov.np/api/3/action"
OUTPUT_DIR = Path(__file__).parent.parent.parent / "nepal-census-data" / "api-downloads"

# All ward-level resources from the NSO "ward" dataset
# Each has ~6,744 records covering every ward in Nepal
WARD_RESOURCES = {
    "ownership": {
        "id": "33134d76-f6d7-4142-b559-c381fef8b323",
        "desc": "Ownership of housing unit",
    },
    "outer-walls": {
        "id": "5c4f7598-519d-42a4-9905-dd28ab12f6b8",
        "desc": "Materials used for outer walls",
    },
    "roof-type": {
        "id": "6fa39788-fe1d-4e35-a95b-26274b2fdba5",
        "desc": "Type of roof",
    },
    "floor-type": {
        "id": "3c8343be-e4e6-4dcd-a016-73fa086d70b7",
        "desc": "Type of floor",
    },
    "drinking-water": {
        "id": "862de773-9b93-4106-90b9-c3d34b26149e",
        "desc": "Main source of drinking water",
    },
    "cooking-fuel": {
        "id": "f3ff6897-3879-46f3-a31a-64ec34abd7c0",
        "desc": "Type of fuel used for cooking",
    },
    "lighting": {
        "id": "395655e4-235f-4401-a9aa-6e624120a572",
        "desc": "Usual source of lighting",
    },
    "toilet": {
        "id": "4fc7d34e-be6f-4df6-b75f-d20c1ee5bbc7",
        "desc": "Type of toilet facility",
    },
}

# We'll also check for additional datasets beyond the "ward" package
# These are discovered from the package_list API
ADDITIONAL_PACKAGES_TO_CHECK = [
    "local-level",
    "district-level",
    "population-census-2021",
    "national-population-and-housing-census-2021-individual",
    "national-population-and-housing-census-2021-household",
]

# ─── SSL WORKAROUND ─────────────────────────────────────────────────────────
# NSO's SSL certificate is expired; bypass verification for this domain only
_ctx = ssl.create_default_context()
_ctx.check_hostname = False
_ctx.verify_mode = ssl.CERT_NONE


def api_get(endpoint, params=None, retries=3, delay=5):
    """Make an API GET request with retry logic."""
    url = f"{API_BASE}/{endpoint}"
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"

    for attempt in range(retries):
        try:
            req = urllib.request.Request(url)
            req.add_header("User-Agent", "NepalCensusExtractor/1.0 (Python)")
            with urllib.request.urlopen(req, context=_ctx, timeout=120) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if data.get("success"):
                    return data.get("result", {})
                else:
                    print(f"  ⚠ API returned success=false: {data.get('error', 'unknown')}")
                    return None
        except urllib.error.HTTPError as e:
            print(f"  ⚠ HTTP {e.code} on attempt {attempt+1}/{retries}: {url}")
            if attempt < retries - 1:
                time.sleep(delay * (attempt + 1))
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            print(f"  ⚠ Connection error on attempt {attempt+1}/{retries}: {e}")
            if attempt < retries - 1:
                time.sleep(delay * (attempt + 1))
    return None


def download_resource(name, resource_id, desc, limit=10000):
    """Download a single resource via the datastore_search API and save as CSV."""
    print(f"\n  📥 Downloading: {desc}")
    print(f"     Resource ID: {resource_id}")

    result = api_get("datastore_search", {
        "resource_id": resource_id,
        "limit": str(limit),
    })

    if not result:
        print(f"  ❌ Failed to download {name}")
        return False

    records = result.get("records", [])
    total = result.get("total", 0)
    fields = result.get("fields", [])

    print(f"     Records: {len(records)} / {total}")

    if not records:
        print(f"  ⚠ No records returned for {name}")
        return False

    # If there are more records than we got, paginate
    all_records = list(records)
    offset = len(records)
    while offset < total:
        print(f"     Fetching page at offset {offset}...")
        page = api_get("datastore_search", {
            "resource_id": resource_id,
            "limit": str(limit),
            "offset": str(offset),
        })
        if page and page.get("records"):
            all_records.extend(page["records"])
            offset += len(page["records"])
        else:
            break
        time.sleep(1)  # Be gentle with the server

    print(f"     Total fetched: {len(all_records)}")

    # Get column names (skip internal _id field)
    col_names = [f["id"] for f in fields if f["id"] != "_id"]

    # Save as CSV
    csv_path = OUTPUT_DIR / f"{name}.csv"
    with open(csv_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=col_names, extrasaction="ignore")
        writer.writeheader()
        for rec in all_records:
            writer.writerow(rec)

    print(f"  ✅ Saved: {csv_path.name} ({len(all_records)} rows, {len(col_names)} cols)")
    print(f"     Columns: {', '.join(col_names)}")
    return True


def discover_additional_resources():
    """Check other packages on the portal for any additional ward-level data."""
    print("\n" + "=" * 70)
    print("PHASE 2: Discovering additional census datasets")
    print("=" * 70)

    extra_resources = {}

    # First get the full package list
    print("\n  📋 Fetching package list...")
    result = api_get("package_list")
    if result:
        print(f"     Found {len(result)} packages: {result}")
    else:
        print("  ⚠ Could not fetch package list, checking known packages...")

    # Check each known package for resources
    for pkg_name in ADDITIONAL_PACKAGES_TO_CHECK:
        print(f"\n  📦 Checking package: {pkg_name}")
        pkg = api_get("package_show", {"id": pkg_name})
        if not pkg:
            print(f"     ⚠ Package not found or unreachable")
            continue

        resources = pkg.get("resources", [])
        print(f"     Resources: {len(resources)}")

        for res in resources:
            res_name = res.get("name", res.get("description", "unnamed"))
            res_id = res.get("id", "")
            res_format = res.get("format", "unknown")
            datastore = res.get("datastore_active", False)

            # Skip non-data resources
            if res_format.upper() in ("PDF", "DOC", "DOCX"):
                continue

            print(f"     → {res_name} ({res_format}, datastore={'yes' if datastore else 'no'})")
            print(f"       ID: {res_id}")

            # Check if it's a ward-level resource we don't already have
            ward_ids = {r["id"] for r in WARD_RESOURCES.values()}
            if res_id not in ward_ids and datastore:
                # Quick peek at the data
                peek = api_get("datastore_search", {
                    "resource_id": res_id,
                    "limit": "2",
                })
                if peek:
                    total = peek.get("total", 0)
                    fields = [f["id"] for f in peek.get("fields", []) if f["id"] != "_id"]
                    print(f"       Total records: {total}")
                    print(f"       Columns: {', '.join(fields[:10])}{'...' if len(fields) > 10 else ''}")

                    if total > 0:
                        safe_name = pkg_name + "_" + res_name.replace(" ", "-").replace("/", "-")[:50]
                        extra_resources[safe_name] = {
                            "id": res_id,
                            "desc": res_name,
                            "total": total,
                            "columns": fields,
                            "package": pkg_name,
                        }

    return extra_resources


def download_extra_resources(extra_resources):
    """Download any additionally discovered resources."""
    if not extra_resources:
        print("\n  ℹ No additional resources to download.")
        return

    print(f"\n  📥 Downloading {len(extra_resources)} additional resources...")
    for name, info in extra_resources.items():
        download_resource(name, info["id"], info["desc"])
        time.sleep(2)  # Be gentle


def verify_downloads():
    """Verify existing downloads."""
    print("\n" + "=" * 70)
    print("VERIFICATION: Checking downloaded files")
    print("=" * 70)

    if not OUTPUT_DIR.exists():
        print("  ⚠ Output directory does not exist. Run without --verify first.")
        return

    for csv_file in sorted(OUTPUT_DIR.glob("*.csv")):
        with open(csv_file, "r", encoding="utf-8") as f:
            reader = csv.reader(f)
            headers = next(reader, [])
            rows = sum(1 for _ in reader)
        print(f"  ✅ {csv_file.name}: {rows} rows, {len(headers)} columns")
        print(f"     Columns: {', '.join(headers)}")


def main():
    if "--verify" in sys.argv:
        verify_downloads()
        return

    # Create output directory
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    print("=" * 70)
    print("Nepal Census 2078 (2021) — Ward-Level Data Extractor")
    print(f"Output: {OUTPUT_DIR}")
    print("=" * 70)

    # ── Phase 1: Download known ward-level resources ──
    print("\n" + "=" * 70)
    print("PHASE 1: Downloading 8 known ward-level datasets")
    print("=" * 70)

    success = 0
    failed = 0
    for name, info in WARD_RESOURCES.items():
        if download_resource(name, info["id"], info["desc"]):
            success += 1
        else:
            failed += 1
        time.sleep(2)  # Be gentle with the server

    print(f"\n  Phase 1 Summary: {success} succeeded, {failed} failed")

    # ── Phase 2: Discover and download additional datasets ──
    extra = discover_additional_resources()
    download_extra_resources(extra)

    # ── Summary ──
    print("\n" + "=" * 70)
    print("DOWNLOAD COMPLETE")
    print("=" * 70)
    total_files = len(list(OUTPUT_DIR.glob("*.csv")))
    print(f"  Total CSV files: {total_files}")
    print(f"  Output directory: {OUTPUT_DIR}")
    print(f"\n  Run with --verify to check downloads.")

    # Save metadata
    metadata = {
        "source": "data.nsonepal.gov.np",
        "api": f"{API_BASE}/datastore_search",
        "downloaded_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "ward_resources": WARD_RESOURCES,
        "extra_resources": {k: {kk: vv for kk, vv in v.items() if kk != "columns"}
                           for k, v in extra.items()},
    }
    meta_path = OUTPUT_DIR / "_metadata.json"
    with open(meta_path, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
    print(f"  Metadata saved: {meta_path.name}")


if __name__ == "__main__":
    main()
