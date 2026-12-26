[app]
title = ME SOUNDS
package.name = mesounds
package.domain = com.reezy
source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,lrc,json
version = 1.0.0
requirements = python3,kivy,mutagen
orientation = portrait
fullscreen = 0

# Audio library access on Android. Android may also require runtime permission
# handling in the app before browsing shared storage.
android.permissions = READ_MEDIA_AUDIO,READ_EXTERNAL_STORAGE
android.api = 35
android.minapi = 23
android.ndk = 27c
android.archs = arm64-v8a
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
