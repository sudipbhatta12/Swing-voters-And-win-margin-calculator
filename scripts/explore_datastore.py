#!/usr/bin/env python3
"""
Deep exploration of the NSO Data Portal using DataStore API.
Uses datastore_search and datastore_search_sql to examine:
  1. Column names/fields in each resource
  2. Sample data rows
  3. SQL queries to find population/caste/ethnicity columns
"""
import json, ssl, urllib.request, urllib.parse, sys, time

API_BASE = "https://data.nsonepal.gov.np/api/3/action"

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

def api_get(endpoint, params=None, retries=2, delay=3):
    url = f"{API_BASE}/{endpoint}"
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url)
            req.add_header("User-Agent", "NepalCensusExplorer/1.0")
            with urllib.request.urlopen(req, context=ctx, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if data.get("success"):
                    return data.get("result", {})
                else:
                    return None
        except Exception as e:
            if attempt < retries - 1:
                time.sleep(delay)
            else:
                return None
    return None

def sql_query(sql):
    """Execute a SQL query against the DataStore."""
    return api_get("datastore_search_sql", {"sql": sql})

# ============================================================
# PHASE 1: Get all packages and their resources
# ============================================================
print("=" * 70)
print("PHASE 1: Listing all packages with API-accessible resources")
print("=" * 70)

pkgs_result = api_get("package_list")
if not pkgs_result:
    print("ERROR: Could not get package list")
    sys.exit(1)

pkg_names = pkgs_result
print(f"Total packages: {len(pkg_names)}")

# Collect ALL API-accessible (datastore_active) resources
all_resources = []
for pkg_name in pkg_names:
    pkg = api_get("package_show", {"id": pkg_name})
    if not pkg:
        print(f"  SKIP {pkg_name} (could not fetch)")
        continue
    resources = pkg.get("resources", [])
    for r in resources:
        if r.get("datastore_active", False):
            all_resources.append({
                "package": pkg_name,
                "package_title": pkg.get("title", pkg_name),
                "name": r.get("name", r.get("description", "unnamed")),
                "id": r.get("id", ""),
                "format": r.get("format", "?"),
            })
    print(f"  {pkg_name}: {sum(1 for r in resources if r.get('datastore_active'))} API-accessible resources")

print(f"\nTotal API-accessible resources: {len(all_resources)}")

# ============================================================
# PHASE 2: Query each resource for column names & sample data
# ============================================================
print("\n" + "=" * 70)
print("PHASE 2: Examining fields/columns in each resource (limit=2 rows)")
print("=" * 70)

# Keywords that suggest population/caste/ethnicity/demographic data
INTERESTING_KEYWORDS = [
    "population", "caste", "ethnicity", "ethnic", "religion", "language",
    "age", "sex", "male", "female", "total", "ward", "jati", "jaat",
    "mother tongue", "birth", "death", "household", "migration",
    "literacy", "education", "disability", "marital", "occupation"
]

interesting_resources = []
output_lines = []

for i, res in enumerate(all_resources):
    rid = res["id"]
    name = res["name"]
    pkg = res["package"]
    
    # Query with limit=2 to just get column structure + 2 sample rows
    result = api_get("datastore_search", {"resource_id": rid, "limit": 2})
    
    if not result:
        line = f"\n[{i+1}/{len(all_resources)}] {pkg} / {name}\n  resource_id: {rid}\n  STATUS: FAILED to query"
        print(line)
        output_lines.append(line)
        continue
    
    fields = result.get("fields", [])
    total = result.get("total", 0)
    records = result.get("records", [])
    
    # Get column names
    col_names = [f.get("id", "?") for f in fields if f.get("id") != "_id"]
    col_types = {f.get("id"): f.get("type", "?") for f in fields}
    
    # Check if any column names match interesting keywords
    all_cols_lower = " ".join(col_names).lower()
    name_lower = name.lower()
    matched_keywords = [kw for kw in INTERESTING_KEYWORDS 
                        if kw in all_cols_lower or kw in name_lower]
    
    is_interesting = len(matched_keywords) > 0
    if is_interesting:
        interesting_resources.append({
            **res,
            "total_records": total,
            "columns": col_names,
            "matched_keywords": matched_keywords,
            "sample": records[:2]
        })
    
    line = f"\n[{i+1}/{len(all_resources)}] {pkg} / {name}"
    line += f"\n  resource_id: {rid}"
    line += f"\n  Total records: {total}"
    line += f"\n  Columns ({len(col_names)}): {', '.join(col_names)}"
    if is_interesting:
        line += f"\n  *** INTERESTING! Matched keywords: {matched_keywords}"
    if records:
        line += f"\n  Sample row: {json.dumps(records[0], ensure_ascii=False)[:300]}"
    
    print(line)
    output_lines.append(line)
    
    # Be nice to the API
    if i % 10 == 9:
        time.sleep(1)

# ============================================================
# PHASE 3: Summary of interesting resources
# ============================================================
print("\n\n" + "=" * 70)
print(f"PHASE 3: INTERESTING RESOURCES SUMMARY ({len(interesting_resources)} found)")
print("=" * 70)

for ir in interesting_resources:
    print(f"\n{'─'*50}")
    print(f"Package: {ir['package']}")
    print(f"Name: {ir['name']}")
    print(f"Resource ID: {ir['id']}")
    print(f"Total Records: {ir['total_records']}")
    print(f"Matched Keywords: {ir['matched_keywords']}")
    print(f"Columns: {ir['columns']}")
    if ir['sample']:
        print(f"Sample row 1: {json.dumps(ir['sample'][0], ensure_ascii=False)[:500]}")

# ============================================================
# PHASE 4: SQL queries to search for specific patterns
# ============================================================
print("\n\n" + "=" * 70)
print("PHASE 4: SQL exploration on promising resources")
print("=" * 70)

# Try SQL on resources that have many records (likely ward-level = ~6744 records)
for ir in interesting_resources:
    if ir["total_records"] > 500:
        rid = ir["id"]
        print(f"\n--- SQL on: {ir['name']} ({ir['total_records']} records) ---")
        
        # Get distinct values for columns that might indicate geographic level
        for col in ir["columns"][:8]:
            col_lower = col.lower()
            if any(kw in col_lower for kw in ["district", "province", "ward", "local", "municipality", "level", "area"]):
                try:
                    sql = f'SELECT DISTINCT "{col}" FROM "{rid}" LIMIT 20'
                    sql_result = sql_query(sql)
                    if sql_result and sql_result.get("records"):
                        vals = [str(r.get(col, "")) for r in sql_result["records"][:20]]
                        print(f"  Distinct values for '{col}': {vals}")
                except:
                    pass
        time.sleep(0.5)

# ============================================================
# PHASE 5: Specifically try the population-census-2021 resources
# ============================================================
print("\n\n" + "=" * 70)
print("PHASE 5: Deep dive into population-census-2021 package")
print("=" * 70)

census_pkg = api_get("package_show", {"id": "population-census-2021"})
if census_pkg:
    resources = census_pkg.get("resources", [])
    print(f"Total resources in population-census-2021: {len(resources)}")
    for r in resources:
        rid = r.get("id", "")
        name = r.get("name", r.get("description", "unnamed"))
        fmt = r.get("format", "?")
        ds = r.get("datastore_active", False)
        print(f"\n  [{fmt}] {name}")
        print(f"    datastore_active: {ds}")
        if ds:
            # Query it
            result = api_get("datastore_search", {"resource_id": rid, "limit": 3})
            if result:
                fields = result.get("fields", [])
                total = result.get("total", 0)
                records = result.get("records", [])
                col_names = [f.get("id", "?") for f in fields if f.get("id") != "_id"]
                print(f"    Records: {total}")
                print(f"    Columns: {col_names}")
                if records:
                    print(f"    Sample: {json.dumps(records[0], ensure_ascii=False)[:400]}")
            time.sleep(0.5)

# ============================================================
# PHASE 6: Try the local-level package (had encoding issues)
# ============================================================
print("\n\n" + "=" * 70)
print("PHASE 6: Deep dive into local-level package")
print("=" * 70)

local_pkg = api_get("package_show", {"id": "local-level"})
if local_pkg:
    resources = local_pkg.get("resources", [])
    active = [r for r in resources if r.get("datastore_active")]
    print(f"Total resources: {len(resources)}, API-accessible: {len(active)}")
    for r in active[:30]:  # Check first 30
        rid = r.get("id", "")
        name = r.get("name", r.get("description", "unnamed"))
        try:
            name_safe = name.encode('utf-8', errors='replace').decode('utf-8')
        except:
            name_safe = "(encoding error)"
        
        result = api_get("datastore_search", {"resource_id": rid, "limit": 2})
        if result:
            fields = result.get("fields", [])
            total = result.get("total", 0)
            records = result.get("records", [])
            col_names = [f.get("id", "?") for f in fields if f.get("id") != "_id"]
            print(f"\n  {name_safe}")
            print(f"    ID: {rid} | Records: {total}")
            print(f"    Columns: {col_names}")
            if records:
                print(f"    Sample: {json.dumps(records[0], ensure_ascii=False)[:400]}")
        time.sleep(0.3)

print("\n\nDONE!")
