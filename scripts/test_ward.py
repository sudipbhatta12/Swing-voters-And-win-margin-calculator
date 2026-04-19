import urllib.request
import json
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

url_ward = 'https://censusapi.cbs.gov.np/api/v1/population/caste?province=3&district=27&municipality=1&ward=1'
url_mun = 'https://censusapi.cbs.gov.np/api/v1/population/caste?province=3&district=27&municipality=1'

for url in [url_ward, url_mun]:
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=10) as r:
            data = json.loads(r.read())
            cats = data['data']['categories'][:5]
            total = data['data']['countSeries'][0]['total']
            print(f"{url.split('?')[-1]} -> Categories: {cats} Total: {total}")
    except Exception as e:
        print(f"Error for {url}: {e}")
