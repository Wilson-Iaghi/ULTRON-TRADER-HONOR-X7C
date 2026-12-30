[app]
title = ULTRON TRADER
package.name = ultrontrader
package.domain = org.ultron.honorx7c
source.dir = .
source.include_exts = py,png,jpg,kv,json
version = 1.4.2
p4a.branch = v2024.01.21
requirements = python3,kivy,certifi
orientation = portrait
icon.filename = assets/ultron_icon.png
fullscreen = 0
android.permissions = INTERNET,ACCESS_NETWORK_STATE,FOREGROUND_SERVICE,FOREGROUND_SERVICE_DATA_SYNC,POST_NOTIFICATIONS,WAKE_LOCK
services = ultron:service_main.py:foreground:sticky
android.api = 34
android.build_tools_version = 35.0.0
android.minapi = 23
android.archs = arm64-v8a
android.accept_sdk_license = True
# Etapa 3: sem backup Android (chaves de IA e estado paper não vão
# para backup na nuvem) e artefato release quando assinado.
android.allow_backup = False
android.release_artifact = apk

[buildozer]
log_level = 2
warn_on_root = 1

# Device target: HONOR X7c e Xiaomi Redmi Note 14 / Android 14
# ARM64 build; target SDK 34. O tipo dataSync do servico e declarado
# no manifesto gerado (template p4a nao emite foregroundServiceType).


