#!/usr/bin/env python3
"""Run full verification and save output."""
import subprocess, sys, os
env = os.environ.copy()
env['PYTHONIOENCODING'] = 'utf-8'
result = subprocess.run(
    [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'verify_all.py')],
    capture_output=True, text=True, encoding='utf-8', env=env
)
out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'full_verification_report.txt')
with open(out_path, 'w', encoding='utf-8') as f:
    f.write(result.stdout)
    if result.stderr:
        f.write('\n--- STDERR ---\n')
        f.write(result.stderr)
print(f"Report saved to {out_path}")
print(f"Exit code: {result.returncode}")
# Print a preview
lines = result.stdout.strip().split('\n')
for line in lines[:5]:
    print(line)
print('...')
for line in lines[-10:]:
    print(line)
