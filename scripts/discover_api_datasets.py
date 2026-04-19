#!/usr/bin/env python3
"""Quick scan of ALL datasets on the NSO Data Portal API."""
import json, ssl, urllib.request

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

def get(url):
    req = urllib.request.Request(url)
    req.add_header("User-Agent", "Mozilla/5.0")
    with urllib.request.urlopen(req, context=ctx, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))

print("=" * 70)
print("ALL DATASETS ON data.nsonepal.gov.np")
print("=" * 70)

pkgs = get("https://data.nsonepal.gov.np/api/3/action/package_list")
pkg_list = pkgs.get("result", [])
print(f"\nTotal packages: {len(pkg_list)}")
for p in pkg_list:
    print(f"  - {p}")

print("\n" + "=" * 70)
print("DETAILED BREAKDOWN — Resources in each dataset")
print("=" * 70)

for pkg_name in pkg_list:
    try:
        pkg = get(f"https://data.nsonepal.gov.np/api/3/action/package_show?id={pkg_name}")
        p = pkg.get("result", {})
        title = p.get("title", pkg_name)
        resources = p.get("resources", [])
        print(f"\n{'='*50}")
        print(f"PACKAGE: {title}")
        print(f"  ID: {pkg_name}")
        print(f"  Resources: {len(resources)}")
        for r in resources:
            name = r.get("name", r.get("description", "unnamed"))
            fmt = r.get("format", "?")
            ds = "YES" if r.get("datastore_active", False) else "no"
            rid = r.get("id", "")
            print(f"  [{fmt:>4}] {name}")
            print(f"         API-accessible: {ds}  |  resource_id: {rid}")
    except Exception as e:
        print(f"\n  {pkg_name}: ERROR - {e}")
