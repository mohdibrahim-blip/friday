"""
Quick manual test for AppService — run with: python test_launcher.py
Run from the project root (same folder as main.py).
"""

from services.app_service import AppService

svc = AppService()  # loads the existing cache, does not rebuild

print("--- matching ---")
for name in ["calculator", "capcut", "control panel", "access"]:
    entry = svc.find(name)
    print(name, "->", entry.name if entry else "NOT FOUND")

print("\n--- launching Calculator ---")
success, msg = svc.launch("calculator")
print(success, msg)

print("\n--- launching CapCut ---")
success, msg = svc.launch("capcut")
print(success, msg)
