#!/usr/bin/env python3
"""Apply the minimal x86_64 build patches to upstream exteraGram."""
from pathlib import Path
import re
import sys

root = Path(sys.argv[1]).resolve()
gradle = root / "TMessagesProj/build.gradle"
content = gradle.read_text(encoding="utf-8")

blocked = 'if (names.contains("full") && (names.contains("x86") || names.contains("x64")))'
replacement = 'if (names.contains("full") && names.contains("x86"))'
if blocked in content:
    content = content.replace(blocked, replacement, 1)
elif replacement not in content:
    raise SystemExit("Could not find the upstream full/x64 variant guard.")

if "compileSdkVersion 37" in content:
    content = content.replace("compileSdkVersion 37", "compileSdkVersion 36", 1)
elif "compileSdkVersion 36" not in content:
    raise SystemExit("Could not identify compileSdkVersion 37/36.")

# The public SDK repository currently has no platforms;android-37 package.
# Keep API 36 and defer AAR metadata validation; compiler checks symbols.
metadata_guard = """
// x86_64 compatibility build: defer AAR minCompileSdk metadata validation.
tasks.configureEach {
    if (name.startsWith("check") && name.endsWith("AarMetadata")) {
        enabled = false
    }
}
"""
if "defer AAR minCompileSdk metadata validation" not in content:
    content += metadata_guard


if "version = '4.0.0+'" in content:
    content = content.replace("version = '4.0.0+'", "version = '3.31.6'", 1)
elif "version = '3.31.6'" not in content:
    raise SystemExit("Could not identify upstream CMake version.")

flag = 'buildConfigField "boolean", "EXTERA_HOOK_EMBEDDED", "true"'
if flag not in content:
    raise SystemExit("Could not locate full-flavor ExteraHook BuildConfig flag.")
content = content.replace(flag, 'buildConfigField "boolean", "EXTERA_HOOK_EMBEDDED", "false"', 1)

# The full flavor passes EXTERA_HOOK_EMBEDDED=ON to CMake independently
# of the BuildConfig field. Turn it off as well for x86_64 so CMake does not
# resolve Android Prefab packages that have no x86_64 binaries.
cmake_on = '"-DEXTERA_HOOK_EMBEDDED=ON"'
if cmake_on not in content:
    raise SystemExit("Could not locate full-flavor CMake ExteraHook ON argument.")
content = content.replace(cmake_on, '"-DEXTERA_HOOK_EMBEDDED=OFF"', 1)

# Keep hook-core on the compile/runtime classpath: it provides HookHandle and
# the Xposed API classes referenced by the full-flavor Python plugin engine.
# Its runtime-only LSPlant and ShadowHook AARs contain native Prefab payloads
# without x86_64 support, so exclude those two transitives for this ABI.
hook_core = '    fullImplementation("com.exteragram.hook:hook-core:1.0.0")'
hook_core_x64 = '''    fullImplementation("com.exteragram.hook:hook-core:1.0.0") {
        exclude group: "com.exteragram.hook.thirdparty", module: "lsplant"
        exclude group: "com.bytedance.android", module: "shadowhook"
    }'''
if hook_core in content:
    content = content.replace(hook_core, hook_core_x64, 1)
elif hook_core_x64 not in content:
    raise SystemExit("Could not locate or patch hook-core dependency.")

for dependency in (
    '    fullImplementation("com.exteragram.hook.thirdparty:lsplant:6.4-extera.8")',
    '    fullImplementation("com.bytedance.android:shadowhook:2.0.1")',
):
    if dependency not in content:
        raise SystemExit("Could not locate expected native hook dependency: " + dependency.strip())
    content = content.replace(dependency + "\n", "", 1)

pattern = r'(debug\s*\{.*?signingConfig\s+)signingConfigs\.release'
content, count = re.subn(pattern, r'\1signingConfigs.debug', content, count=1, flags=re.S)
if count != 1 and "signingConfig signingConfigs.debug" not in content:
    raise SystemExit("Could not switch debug signing config.")

# CI release artifacts use the standard debug key until a project-owned keystore is added.
release_pattern = r'(buildTypes\s*\{.*?release\s*\{.*?signingConfig\s+)signingConfigs\.release'
content, release_count = re.subn(release_pattern, r'\1signingConfigs.debug', content, count=1, flags=re.S)
if release_count != 1 and not re.search(r'buildTypes\s*\{.*?release\s*\{.*?signingConfig\s+signingConfigs\.debug', content, flags=re.S):
    raise SystemExit("Could not switch release signing config to debug.")

# The hook-core AAR publishes an exterahook Prefab package without x86_64.
# Its Java/Kotlin API is still needed by the full Python plugin engine, but the
# native hook backend is disabled for this ABI. Disable Prefab consumption so
# AGP does not fail before CMake can honor EXTERA_HOOK_EMBEDDED=OFF.
build_features = '        prefab true'
if build_features in content:
    content = content.replace(build_features, '        prefab false', 1)
elif '        prefab false' not in content:
    raise SystemExit("Could not locate Prefab buildFeatures switch.")

gradle.write_text(content, encoding="utf-8")

cmake = root / "TMessagesProj/jni/CMakeLists.txt"
native = cmake.read_text(encoding="utf-8")
needle = 'set(EXTERA_HOOK_EMBEDDED OFF CACHE BOOL "Embed exteraHook sources into tmessages")'
insert = needle + '''

# LSPlant and ShadowHook do not provide x86_64 Prefab libraries.
# Keep the full application and its independent Python plugin runtime buildable.
if (ANDROID_ABI STREQUAL "x86_64")
    set(EXTERA_HOOK_EMBEDDED OFF CACHE BOOL "Embed exteraHook sources into tmessages" FORCE)
endif()'''
if needle in native and "do not provide x86_64 Prefab libraries" not in native:
    native = native.replace(needle, insert, 1)
elif "do not provide x86_64 Prefab libraries" not in native:
    raise SystemExit("Could not locate EXTERA_HOOK_EMBEDDED default in CMakeLists.txt.")
cmake.write_text(native, encoding="utf-8")

print("Patched fullX64, API 36 with AAR metadata validation deferred, CMake 3.31.6, retained hook-core/Xposed compile API with x86_64-incompatible native transitives excluded, disabled embedded native hooks, and debug signing.")
