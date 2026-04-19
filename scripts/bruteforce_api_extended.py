import urllib.request
import json
import ssl
import time

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

base = 'https://censusapi.cbs.gov.np/api/v1/'
qs = '?province=3&district=27&municipality=1'

endpoints = [
    # Variations of caste
    'caste/ward', 'caste/highlight/ward', 'caste', 
    'castes/ward', 'castes/highlight/ward', 'castes',
    'jati/ward', 'jatjati/ward',
    
    # Variations of ethnicity
    'ethnicity/ward', 'ethnicity/highlight/ward', 'ethnicity',
    'ethnic/ward', 'ethnicities/ward',
    
    # Combinations
    'caste-ethnicity/ward', 'caste_ethnicity/ward', 
    'caste-ethnicity/highlight/ward', 'caste_ethnicity/highlight/ward',
    
    # Language / Mother tongue
    'language/ward', 'language/highlight/ward', 'language',
    'mother-tongue/ward', 'mother_tongue/ward', 'mothertongue/ward',
    
    # Religion
    'religion/ward', 'religion/highlight/ward', 'religion',
    'religions/ward',
    
    # Social / Demographic broad endpoints
    'social/ward', 'social/highlight/ward', 'social',
    'demography/ward', 'demography/highlight/ward', 'demographic/ward',
    'population/caste', 'population/ethnicity',
    
    # Result / Reports
    'result/caste/ward', 'report/caste/ward', 'data/caste/ward',
    
    # Known prefixes + caste
    'highlight/caste/ward', 'highlight/ethnicity/ward',
]

print("Starting extensive brute-force of censusapi endpoints...")

found = []

for p in endpoints:
    url = f"{base}{p}{qs}"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=3) as r:
            if r.getcode() == 200:
                data = json.loads(r.read())
                is_dict = isinstance(data.get('data'), dict)
                keys = list(data.get('data', {}).keys())[:5] if is_dict else "List data"
                print(f"[SUCCESS] {p} -> Keys: {keys}")
                found.append(p)
    except urllib.error.HTTPError as e:
        if e.code not in [404, 401]:
            print(f"[{e.code}] {p}")
    except Exception as e:
        pass
    
    time.sleep(0.3)

print('\n--- Found Endpoints ---')
for f in found:
    print(f)
