import urllib.request
import re
import ssl
from bs4 import BeautifulSoup

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

url = 'https://censusnepal.cbs.gov.np/results/downloads/ward?type=data'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})

print("Fetching page...")
with urllib.request.urlopen(req, context=ctx, timeout=15) as r:
    html = r.read().decode('utf-8')

# Find all script tags
js_files = re.findall(r'<script[^>]*src="([^"]+)"[^>]*>', html)
print(f"Found {len(js_files)} JS files. Scanning for API routes...")

base_url = 'https://censusnepal.cbs.gov.np'
api_routes = set()

for js in js_files:
    if not js.startswith('http'):
        if js.startswith('/'):
            js_url = base_url + js
        else:
            js_url = base_url + '/' + js
    else:
        js_url = js
        
    try:
        req = urllib.request.Request(js_url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req, context=ctx, timeout=10) as r:
            js_content = r.read().decode('utf-8')
            
            # Look for common API patterns
            endpoints = re.findall(r'[\'"](/api/[^\'"]+)[\'"]', js_content)
            urls = re.findall(r'https?://[^\s\'"]*api[^\s\'"]*', js_content)
            
            for e in endpoints: api_routes.add(e)
            for u in urls: api_routes.add(u)
    except Exception as e:
        pass

print("\n--- Found API Routes ---")
for route in sorted(api_routes):
    print(route)
