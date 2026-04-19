#!/usr/bin/env python3
"""Run verification and save output."""
import subprocess, sys, os
env = os.environ.copy()
env['PYTHONIOENCODING'] = 'utf-8'
result = subprocess.run(
    [sys.executable, os.path.join(os.path.dirname(__file__), 'verify_census.py')],
    capture_output=True, text=True, encoding='utf-8', env=env
)
out_path = os.path.join(os.path.dirname(__file__), 'census_report.txt')
with open(out_path, 'w', encoding='utf-8') as f:
    f.write(result.stdout)
    if result.stderr:
        f.write('\n--- STDERR ---\n')
        f.write(result.stderr)
print(f"Report saved to {out_path}")
