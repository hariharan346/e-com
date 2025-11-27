#!/usr/bin/env python
"""
Run this script to set up media directories
Usage: python setup_media.py
"""

import os
from pathlib import Path

# Get the project base directory (where manage.py is)
BASE_DIR = Path(__file__).resolve().parent

# Define media root
MEDIA_ROOT = BASE_DIR / "media"

# Create necessary directories
directories = [
    MEDIA_ROOT / "products",
    MEDIA_ROOT / "brands",
    MEDIA_ROOT / "collections",
]

print("Setting up media directories...")
print(f"Base directory: {BASE_DIR}")
print(f"Media root: {MEDIA_ROOT}")
print("-" * 50)

for directory in directories:
    if not directory.exists():
        directory.mkdir(parents=True, exist_ok=True)
        print(f"✓ Created: {directory}")
    else:
        print(f"✓ Already exists: {directory}")

print("-" * 50)
print("✓ Media directories setup complete!")
print("\nDirectory structure:")
for root, dirs, files in os.walk(MEDIA_ROOT):
    level = root.replace(str(MEDIA_ROOT), '').count(os.sep)
    indent = ' ' * 2 * level
    print(f"{indent}{os.path.basename(root)}/")