[app]
title = Generador d'Actes
package.name = generadoractes
package.domain = cat.jordi
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,docx
source.exclude_dirs = .git,__pycache__,tests
version = 0.1.0
requirements = python3,kivy,pyjnius
orientation = portrait
fullscreen = 0
android.api = 35
android.minapi = 24
android.archs = arm64-v8a, armeabi-v7a
android.accept_sdk_license = True
android.permissions = READ_MEDIA_IMAGES,READ_MEDIA_VIDEO,READ_MEDIA_AUDIO
android.enable_androidx = True
android.add_src = android_src
p4a.branch = master

[buildozer]
log_level = 2
warn_on_root = 1
