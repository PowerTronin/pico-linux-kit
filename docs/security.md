# Security model

Pico Linux Kit intentionally exposes a small allowlisted ADB surface.

Allowed operations in v1:

- list devices and read properties;
- install an explicit local APK path;
- launch or force-stop an explicit package;
- read package/activity diagnostics;
- read or clear logcat;
- capture screenshots and short screen recordings.

Not exposed in v1:

- arbitrary `adb shell`;
- reboot/root/remount;
- settings mutation;
- uninstall;
- filesystem deletion on device;
- app-data backup/restore.
