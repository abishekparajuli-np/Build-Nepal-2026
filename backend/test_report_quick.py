#!/usr/bin/env python3
import sys
import os

# Get the first available session
processed_dir = "processed"
sessions = [d for d in os.listdir(processed_dir) if os.path.isdir(os.path.join(processed_dir, d))]

if not sessions:
    print("No processed sessions found")
    sys.exit(1)

session_id = sessions[0]
print(f"Testing with session: {session_id}")

# Check if VARI summary exists
vari_summary_path = os.path.join(processed_dir, session_id, "vari", "vari_summary.json")
if os.path.exists(vari_summary_path):
    print(f"✓ VARI summary found")
else:
    print(f"✗ VARI summary not found at: {vari_summary_path}")
    sys.exit(1)

# Check template
template_path = os.path.join("templates", "farmer_report.html")
if os.path.exists(template_path):
    print(f"✓ Template found")
else:
    print(f"✗ Template not found at: {template_path}")
    sys.exit(1)

print("\nAll files present. Report generation should work.")
print(f"\nTest URL: http://localhost:5001/api/video/{session_id}/report")
