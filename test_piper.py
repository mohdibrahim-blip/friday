#!/usr/bin/env python3
import subprocess
import sys

result = subprocess.run(
    [sys.executable, "-m", "pip", "list"],
    capture_output=True,
    text=True,
    cwd=r"C:\Users\mohdi\OneDrive\Desktop\Friday"
)
lines = result.stdout.split('\n')
for line in lines:
    if 'piper' in line.lower():
        print(line)
