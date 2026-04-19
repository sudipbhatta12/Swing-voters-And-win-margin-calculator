import json, glob, os

# Check Lalitpur-3
fp = None
for f in glob.glob(os.path.join('..', 'website', 'data', 'constituencies', '*alitpur*3*')):
    fp = f
    break
if not fp:
    for f in glob.glob(os.path.join('..', 'website', 'data', 'constituencies', '*alitpur*')):
        print(f"Found: {os.path.basename(f)}")

if fp:
    d = json.load(open(fp, encoding='utf-8'))
    e79 = d.get('election_2079', {})
    ptv = d.get('path_to_victory', {})
    print(f"File: {os.path.basename(fp)}")
    print(f"Winner: {e79.get('winner_party', '')} - {e79.get('winner_name', '')} ({e79.get('winner_votes',0):,})")
    print(f"RSP: #{e79.get('rsp_rank',0)} ({e79.get('rsp_votes',0):,})")
    print(f"RSP Base: {ptv.get('rsp_base_votes',0):,}")
    print(f"Win Target: {ptv.get('win_target',0):,}")
    print(f"Votes Needed: {ptv.get('votes_needed',0):,}")
    print(f"Capture Rate: {ptv.get('required_capture_rate',0)}%")
    print(f"Difficulty: {ptv.get('difficulty','')}")
    
    # Check all RSP-won seats
    print("\n=== ALL RSP-WON SEATS ===")
    for f2 in sorted(glob.glob(os.path.join('..', 'website', 'data', 'constituencies', '*.json'))):
        bn = os.path.splitext(os.path.basename(f2))[0]
        if bn == 'index': continue
        d2 = json.load(open(f2, encoding='utf-8'))
        e = d2.get('election_2079', {})
        wp = e.get('winner_party', '')
        if wp in ['RSP', 'रास्वपा', 'Rastriya Swatantra Party', 'राष्ट्रिय स्वतन्त्र पार्टी']:
            p = d2.get('path_to_victory', {})
            print(f"  {bn:25s}  Winner: RSP ({e.get('winner_votes',0):>7,})  WT: {p.get('win_target',0):>7,}  VN: {p.get('votes_needed',0):>6,}  CR: {p.get('required_capture_rate',0):>5}%  Diff: {p.get('difficulty','')}")
