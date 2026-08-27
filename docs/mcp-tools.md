# MCP tools

The server exposes narrow ADB-backed tools instead of arbitrary shell access.

## Device

- `pico_devices()`
- `pico_device_info(serial?)`
- `pico_current_activity(serial?)`

## App lifecycle

- `pico_install_apk(apk_path, serial?, reinstall=true)`
- `pico_launch_package(package_name, serial?)`
- `pico_stop_package(package_name, serial?)`
- `pico_package_info(package_name, serial?)`

## Logs and diagnostics

- `pico_logcat(filter_name="godot_openxr", package_name?, serial?, tail=120)`
- `pico_clear_logcat(serial?)`
- `pico_diagnostic_report(package_name?, serial?)`

## Media

- `pico_screenshot(output_path?, serial?)`
- `pico_screenrecord(seconds=10, output_path?, serial?)`

## Profiles

- `pico_profile_run(profile_name, action, serial?)`

Supported profile actions: `install`, `launch`, `stop`, `logs`, `report`.

For fresh launch verification, use this order: `pico_clear_logcat()`, then `pico_launch_package(...)` or `pico_profile_run(..., action="launch")`, then `pico_diagnostic_report(...)` or `pico_profile_run(..., action="report")`. Do not clear logcat in parallel with launch/report collection.

## Prompts

- `pico_debug_launch_failure(package_name="org.androeed.picocadviewer")`
- `pico_verify_godot_openxr(package_name="org.androeed.picocadviewer")`
- `pico_collect_bug_report(package_name="org.androeed.picocadviewer")`
