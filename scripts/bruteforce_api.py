import urllib.request
import json
import ssl
import time

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

base = 'https://censusapi.cbs.gov.np/api/v1/'
paths = [
    'caste/ward', 'caste/highlight/ward', 'caste/all', 'ethnicity/ward', 'ethnicity/highlight/ward',
    'language/ward', 'language/highlight/ward', 'religion/ward', 'religion/highlight/ward',
    'social/ward', 'social/highlight/ward', 'demography/ward', 'demography/highlight/ward',
    'population/caste/ward', 'report/caste', 'ward/caste', 'ward/ethnicity'
]
qs = '?province=3&district=27&municipality=1'

print("Brute-forcing API paths on censusapi.cbs.gov.np...")

for p in paths:
    url = f"{base}{p}{qs}"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=3) as r:
            if r.getcode() == 200:
                data = json.loads(r.read())
                is_dict = isinstance(data.get('data'), dict)
                keys = list(data.get('data', {}).keys())[:5] if is_dict else "List data"
                print(f"[SUCCESS] {p} -> Keys: {keys}")
                # Print a sample
                print(json.dumps(data, indent=2)[:300])
    except urllib.error.HTTPError as e:
        if e.code != 404:
            print(f"[{e.code}] {p}")
    except Exception as e:
        pass
    
    time.sleep(0.5)

print('Done scanning.')
