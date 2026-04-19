import urllib.request
import json
import ssl
import time

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

base = 'https://censusapi.cbs.gov.np/api/v1/'
qs = '?province=3&district=27&municipality=1'

# Extensive list of potential NSO API topics
topics = [
    # Demographics
    'population/highlight', 'population/caste', 'population/ethnicity',
    'population/religion', 'population/language', 'population/mother-tongue',
    'population/social', 'population/age', 'population/sex', 'population/marital-status',
    
    # Literacy & Education
    'literacy', 'literacy/highlight', 'education', 'education/highlight',
    'education/attendance', 'education/level',
    
    # Economic Activity
    'economic-activity', 'employed', 'economically-active', 'occupation',
    'employment', 'industry', 'unemployment', 'employment/highlight',
    
    # Household & Housing
    'household', 'household/highlight', 'housing', 'housing/highlight',
    'housing/ownership', 'housing/foundation', 'housing/roof', 'housing/floor',
    'drinking-water', 'cooking-fuel', 'lighting-source', 'toilet-facility',
    'household/amenities', 'household-facilities',
    
    # Special Features
    'disability', 'disability/highlight', 'absentee', 'absentee/highlight',
    'migration', 'migration/highlight', 'birth', 'fertility', 'death', 'maternal-death',
    
    # Root level combinations
    'caste', 'ethnicity', 'religion', 'language', 'age', 'marital-status'
]

working_endpoints = {}

print("Probing censusapi.cbs.gov.np for additional demographic indicators...")

for t in topics:
    # Test municipality level
    url = f"{base}{t}{qs}"
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=3) as r:
            if r.getcode() == 200:
                data = json.loads(r.read())
                
                # Try to figure out what data is returned
                sample = ""
                categories = []
                data_obj = data.get('data', {})
                if isinstance(data_obj, dict):
                    if 'categories' in data_obj:
                        categories = data_obj['categories'][:5]
                    else:
                        categories = list(data_obj.keys())[:5]
                elif isinstance(data_obj, list) and len(data_obj) > 0:
                    categories = list(data_obj[0].keys())[:5]
                    
                working_endpoints[t] = categories
                print(f"[FOUND] /{t} -> Sample Keys: {categories}")
    except urllib.error.HTTPError as e:
        # Ignore 404s, they are just endpoints we guessed wrong
        if e.code not in [404, 401, 403]:
            print(f"[ERROR {e.code}] /{t}")
    except Exception as e:
        # Timeout or other connection error
        pass
        
    time.sleep(0.3)

print("\n--- Summary of Available APIs ---")
print(json.dumps(working_endpoints, indent=2))

with open('discovered_apis.json', 'w') as f:
    json.dump(working_endpoints, f, indent=2)
