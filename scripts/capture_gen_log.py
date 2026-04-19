#!/usr/bin/env python3
"""Capture full generation log to see reassignment output."""
import subprocess, sys, os
env = os.environ.copy()
env['PYTHONIOENCODING'] = 'utf-8'
r = subprocess.run(
    [sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'generate_briefings.py'), 'Mahottari_4'],
    capture_output=True, text=True, encoding='utf-8', env=env,
    cwd=os.path.dirname(os.path.abspath(__file__))
)
print("=== STDOUT ===")
print(r.stdout)
if r.stderr:
    print("=== STDERR ===")
    print(r.stderr)
