"""Verify SES data is now populated in generated briefings."""
import re, os

for fn in ['Dhanusa_1_Briefing.html', 'Kathmandu_1_Briefing.html', 'Gorkha_2_Briefing.html']:
    fp = os.path.join(r'c:\Users\Man In Black\Downloads\folder\Swing-Voter-Analysis\briefings', fn)
    if not os.path.exists(fp): continue
    with open(fp, encoding='utf-8') as f:
        html = f.read()
    
    print(f"\n=== {fn} ===")
    
    # Find SES values
    matches = re.findall(r'ses-val">([\d.]+%)', html)
    print(f"  SES values: {matches[:8]}")
    
    # Find local levels matched
    m = re.search(r'(\d+/\d+).*?local levels matched', html)
    if m:
        print(f"  LL matched: {m.group(1)}")
    
    # Census population
    m2 = re.search(r'Census Population.*?stat-value">([\d,]+)', html, re.DOTALL)
    if m2:
        print(f"  Census Pop: {m2.group(1)}")
    
    # Households
    m3 = re.search(r'Households.*?stat-value">([\d,]+)', html, re.DOTALL)
    if m3:
        print(f"  Households: {m3.group(1)}")
    
    # Check datalabels plugin
    if 'chartjs-plugin-datalabels' in html:
        print(f"  Datalabels CDN: YES")
    if 'ChartDataLabels' in html:
        print(f"  ChartDataLabels config: YES")
    if 'caste_ethnicity' in html:
        print(f"  Caste key fixed: YES")
