import urllib.request
import json
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

url = 'https://data.nsonepal.gov.np/api/3/action/package_search?q=caste+OR+ethnicity+OR+ward+OR+microdata&rows=100'

print("Searching CKAN API for packages matching caste/ethnicity/ward...")
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
try:
    with urllib.request.urlopen(req, context=ctx) as r:
        data = json.loads(r.read())
        results = data.get('result', {}).get('results', [])
        print(f"Found {len(results)} packages.")
        for pkg in results:
            print(f"\nPackage: {pkg.get('name')} | {pkg.get('title')}")
            for res in pkg.get('resources', []):
                print(f"  - Resource: {res.get('name')} [{res.get('format')}] (API Active: {res.get('datastore_active')}) (ID: {res.get('id')})")
except Exception as e:
    print(f"Error: {e}")
