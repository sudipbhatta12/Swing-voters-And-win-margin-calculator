import urllib.request
import re
import ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

url = 'https://nsonepal.gov.np'
print(f'Fetching {url}...')
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})

try:
    with urllib.request.urlopen(req, context=ctx, timeout=15) as r:
        html = r.read().decode('utf-8')
        
        # Find all hrefs
        links = re.findall(r'href=[\"\'\s]([^\"\'\s>]+)', html)
        
        print(f"Total links found: {len(links)}")
        
        # Filter for data/census/dashboard/stat related
        keywords = ['census', 'data', 'stat', 'dashboard', 'portal', 'micro', 'result']
        
        interesting = []
        for l in set(links):
            l_lower = l.lower()
            if any(k in l_lower for k in keywords):
                if l.startswith('http'):
                    interesting.append(l)
                elif l.startswith('/'):
                    interesting.append(url + l)
                    
        print('\n--- Potential Data Portals/Links ---')
        for l in sorted(interesting):
            print(f"  {l}")

except Exception as e:
    print(f'Error: {e}')
