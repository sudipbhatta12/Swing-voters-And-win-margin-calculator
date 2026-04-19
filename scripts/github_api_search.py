import urllib.request
import json
import re

url = "https://api.github.com/search/code?q=censusapi.cbs.gov.np"
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
try:
    with urllib.request.urlopen(req) as r:
        data = json.loads(r.read())
        print(f"Found {data.get('total_count')} code results on GitHub.")
        
        urls = set()
        for item in data.get('items', []):
            raw_url = item['html_url'].replace('github.com', 'raw.githubusercontent.com').replace('/blob/', '/')
            try:
                f_req = urllib.request.Request(raw_url, headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(f_req) as fr:
                    content = fr.read().decode('utf-8', errors='ignore')
                    found = re.findall(r'https://censusapi\.cbs\.gov\.np[a-zA-Z0-9/\_\-\?=&\{\}]+', content)
                    urls.update(found)
            except:
                pass
                
        print("\n--- Unique API URLs found ---")
        for u in sorted(urls):
            print(u)
except urllib.error.HTTPError as e:
    print(f"HTTP Error: {e.code} - likely rate limited if 403. Try checking manually.")
except Exception as e:
    print(f"Error: {e}")
