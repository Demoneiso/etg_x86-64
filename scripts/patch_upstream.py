#!/usr/bin/env python3
"""Apply the minimal x86_64 full-flavor build patch to upstream exteraGram."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve()
gradle = root / "TMessagesProj/build.gradle"
text = gradle.read_text(encoding="utf-8")

blocked = 'if (names.contains("full") && (names.contains("x86") || names.contains("x64")))'
replacement = 'if (names.contains("full") && names.contains("x86"))'
if blocked not in text:
    if replacement not in text:
        raise SystemExit("Could not find the upstream full/x64 variant guard; refusing an unsafe patch.")
else:
    text = text.replace(blocked, replacement, 1)

# Debug builds must not depend on a private release keystore.
pattern = r'(debug\s*\{.*?signingConfig\s+)signingConfigs\.release'
text, count = re.subn(pattern, r'\1signingConfigs.debug', text, count=1, flags=re.S)
if count != 1:
    raise SystemExit("Could not switch the debug signing config; refusing an unsafe patch.")

gradle.write_text(text, encoding="utf-8")
print("Patched fullX64 variant enablement and debug signing.")
