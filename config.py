"""Configuration presets for device_simulation.py."""

CHROME_MAJOR_VERSION = 131

DEVICE_PRESETS = {
    "15t_pro": {
        "brand": "Xiaomi",
        "manufacturer": "Xiaomi",
        "model": "2506BPN68G",
        "marketname": "Xiaomi 15T Pro",
        "device": "klimt",
        "product": "klimt_global",
        "build_id": "AP4A.241205.013",
        "incremental": "OS2.0.206.0.VOSMIXM",
        "android_version": "15",
        "android_sdk": "35",
        "security_patch": "2025-09-01",
        "fingerprint": (
            "Xiaomi/klimt_global/klimt:15/AP4A.241205.013/"
            "OS2.0.206.0.VOSMIXM:user/release-keys"
        ),
        "tac_prefix": "86",
    },
    "15_ultra": {
        "brand": "Xiaomi",
        "manufacturer": "Xiaomi",
        "model": "25010PN30G",
        "marketname": "Xiaomi 15 Ultra",
        "device": "xuanyuan",
        "product": "xuanyuan_global",
        "build_id": "AQ3A.240912.001",
        "incremental": "OS2.0.6.0.VOAMIXM",
        "android_version": "15",
        "android_sdk": "35",
        "security_patch": "2025-02-01",
        "fingerprint": (
            "Xiaomi/xuanyuan_global/xuanyuan:15/AQ3A.240912.001/"
            "OS2.0.6.0.VOAMIXM:user/release-keys"
        ),
        "tac_prefix": "86",
    },
}

DEFAULT_PRESET = "15t_pro"
_ACTIVE = DEVICE_PRESETS[DEFAULT_PRESET]

DEVICE_BRAND = _ACTIVE["brand"]
DEVICE_MANUFACTURER = _ACTIVE["manufacturer"]
DEVICE_MODEL = _ACTIVE["model"]
DEVICE_MARKETNAME = _ACTIVE["marketname"]
DEVICE_CODE = _ACTIVE["device"]
DEVICE_PRODUCT = _ACTIVE["product"]
ANDROID_VERSION = _ACTIVE["android_version"]
ANDROID_SDK = _ACTIVE["android_sdk"]
BUILD_ID = _ACTIVE["build_id"]
BUILD_INCREMENTAL = _ACTIVE["incremental"]
BUILD_FINGERPRINT = _ACTIVE["fingerprint"]
SECURITY_PATCH = _ACTIVE["security_patch"]
IMEI_TAC_PREFIX = _ACTIVE["tac_prefix"]

USER_AGENT_TEMPLATES = [
    (
        "Mozilla/5.0 (Linux; Android {android}; {model} Build/{build}; wv) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 "
        "Chrome/{chrome} Mobile Safari/537.36"
    ),
    (
        "Mozilla/5.0 (Linux; Android {android}; {model}) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/{chrome} Mobile Safari/537.36"
    ),
]
