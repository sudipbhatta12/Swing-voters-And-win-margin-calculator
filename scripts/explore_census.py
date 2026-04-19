import urllib.request
import json
import ssl
import re

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

url = 'https://censusnepal.cbs.gov.np/results/downloads/ward?type=data'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})

try:
    with urllib.request.urlopen(req, context=ctx, timeout=15) as r:
        html = r.read().decode('utf-8')
        match = re.search(r'<script id="__NEXT_DATA__" type="application/json">(.*?)</script>', html)
        if match:
            data = json.loads(match.group(1))
            props = data.get('props', {}).get('pageProps', {})
            print('--- PageProps Keys ---')
            for k in props.keys():
                print(f"  {k}")
            
            # Let's inspect 'fallback' if it exists (very common in Next.js)
            if 'fallback' in props:
                print('\n--- Fallback Keys (Often APIs) ---')
                for k in props['fallback'].keys():
                    print(f"  {k}")
                    
            # Let's look at initialReduxState if it exists
            state = props.get('initialReduxState', {})
            if state:
                print(f'\n--- Redux State Keys ---')
                print(list(state.keys()))
                
            # Specifically look for ward data references
            print('\n--- Searching for "ward" in all JSON strings ---')
            json_str = json.dumps(data)
            snippets = re.findall(r'.{0,50}ward.{0,50}', json_str, re.IGNORECASE)
            for s in list(set(snippets))[:10]:
                print(s)
                
except Exception as e:
    print(f'Error: {e}')
