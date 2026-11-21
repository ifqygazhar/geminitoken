"""
Xiaomi device simulator & Waydroid ADB tester (15T Pro / 15 Ultra).

Each session gets unique identifiers (IMEI, Android ID, Serial, Chrome patch)
while keeping the selected Xiaomi hardware identity.
"""

import argparse
import random
import shutil
import string
import subprocess
import uuid
from dataclasses import dataclass, field

import config


# ── Helpers ───────────────────────────────────────────────────────────────────

def _luhn_checksum(number: str) -> int:
    """Return the Luhn check digit for a numeric string."""
    digits = [int(d) for d in number]
    odd_digits = digits[-1::-2]
    even_digits = digits[-2::-2]
    total = sum(odd_digits)
    for d in even_digits:
        total += sum(divmod(d * 2, 10))
    return total % 10


def _generate_imei(tac_prefix: str = config.IMEI_TAC_PREFIX) -> str:
    """Generate a syntactically valid IMEI (15 digits, Luhn-valid)."""
    remaining_tac = max(0, 8 - len(tac_prefix))
    tac = tac_prefix + "".join(random.choices(string.digits, k=remaining_tac))
    serial = "".join(random.choices(string.digits, k=6))
    partial = tac + serial
    check_digit = (10 - _luhn_checksum(partial + "0")) % 10
    return partial + str(check_digit)


def _generate_android_id() -> str:
    """Generate a 16-character hex Android ID."""
    return "".join(random.choices("0123456789abcdef", k=16))


def _generate_serial() -> str:
    """Generate an alphanumeric device serial string."""
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=10))


def _generate_device_fingerprint(
    brand: str, product: str, device: str, android: str, build_id: str, incremental: str
) -> str:
    """Return a realistic Android build fingerprint."""
    return f"{brand}/{product}/{device}:{android}/{build_id}/{incremental}:user/release-keys"


def _random_chrome_patch() -> str:
    """Return a slightly randomised Chrome version string."""
    major = config.CHROME_MAJOR_VERSION
    minor = 0
    build = random.randint(6360, 6380)
    patch = random.randint(70, 100)
    return f"{major}.{minor}.{build}.{patch}"


# ── Device profile dataclass ──────────────────────────────────────────────────

@dataclass
class DeviceProfile:
    imei: str
    android_id: str
    serial: str
    device_fingerprint: str
    user_agent: str
    chrome_version: str
    session_id: str = field(default_factory=lambda: str(uuid.uuid4()))

    model: str = config.DEVICE_MODEL
    marketname: str = config.DEVICE_MARKETNAME
    brand: str = config.DEVICE_BRAND
    manufacturer: str = config.DEVICE_MANUFACTURER
    device: str = config.DEVICE_CODE
    product: str = config.DEVICE_PRODUCT
    android_version: str = config.ANDROID_VERSION
    android_sdk: str = config.ANDROID_SDK
    build_id: str = config.BUILD_ID
    incremental: str = config.BUILD_INCREMENTAL
    security_patch: str = config.SECURITY_PATCH

    def as_headers(self) -> dict:
        """Return HTTP headers that identify this device."""
        return {
            "User-Agent": self.user_agent,
            "X-Device-Model": self.model,
            "X-Android-ID": self.android_id,
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
        }

    def summary(self) -> str:
        """Human-readable summary."""
        return (
            f"Device Profile ({self.marketname})\n"
            f"Model: {self.model} ({self.device}/{self.product})\n"
            f"Android: {self.android_version} (SDK {self.android_sdk})\n"
            f"Fingerprint: {self.device_fingerprint}\n"
            f"IMEI (simulasi): {self.imei}\n"
            f"Android ID: {self.android_id}\n"
            f"Serial: {self.serial}\n"
            f"Session: {self.session_id[:8]}..."
        )


# ── Public factory ────────────────────────────────────────────────────────────

def create_device_profile(preset_name: str = config.DEFAULT_PRESET) -> DeviceProfile:
    """Create a Xiaomi device profile with unique per-session identifiers."""
    if preset_name not in config.DEVICE_PRESETS:
        raise ValueError(f"Preset tidak dikenal: {preset_name}")
    preset = config.DEVICE_PRESETS[preset_name]
    chrome_version = _random_chrome_patch()
    template = random.choice(config.USER_AGENT_TEMPLATES)
    user_agent = template.format(
        android=preset["android_version"],
        model=preset["model"],
        build=preset["build_id"],
        chrome=chrome_version,
    )
    fingerprint = preset.get("fingerprint") or _generate_device_fingerprint(
        preset["brand"],
        preset["product"],
        preset["device"],
        preset["android_version"],
        preset["build_id"],
        preset["incremental"],
    )
    return DeviceProfile(
        imei=_generate_imei(preset.get("tac_prefix", "86")),
        android_id=_generate_android_id(),
        serial=_generate_serial(),
        device_fingerprint=fingerprint,
        user_agent=user_agent,
        chrome_version=chrome_version,
        model=preset["model"],
        marketname=preset["marketname"],
        brand=preset["brand"],
        manufacturer=preset["manufacturer"],
        device=preset["device"],
        product=preset["product"],
        android_version=preset["android_version"],
        android_sdk=preset["android_sdk"],
        build_id=preset["build_id"],
        incremental=preset["incremental"],
        security_patch=preset["security_patch"],
    )


def apply_to_waydroid(profile: DeviceProfile, serial: str = "") -> None:
    """Apply safe Xiaomi identity properties + Android ID onto a running Waydroid via ADB."""
    adb = shutil.which("adb")
    if not adb:
        raise RuntimeError("adb tidak ditemukan di PATH")
    base = [adb] + (["-s", serial] if serial else [])

    # Skip ro.hardware, ro.board.platform, *.board, ro.build.type=user, and *.version.sdk=35
    # to avoid crashing Waydroid HALs (gatekeeper.waydroid.so) or VINTF mismatch dialog.
    cmds = []
    for prefix in (
        "ro.product",
        "ro.product.system",
        "ro.product.system_ext",
        "ro.product.vendor",
        "ro.product.odm",
        "ro.product.product",
    ):
        cmds.extend([
            f"resetprop -n {prefix}.brand '{profile.brand}'",
            f"resetprop -n {prefix}.manufacturer '{profile.manufacturer}'",
            f"resetprop -n {prefix}.model '{profile.model}'",
            f"resetprop -n {prefix}.device '{profile.device}'",
            f"resetprop -n {prefix}.name '{profile.product}'",
            f"resetprop -n {prefix}.marketname '{profile.marketname}'",
        ])

    for prefix in (
        "ro.build",
        "ro.system.build",
        "ro.system_ext.build",
        "ro.vendor.build",
        "ro.odm.build",
        "ro.product.build",
    ):
        cmds.extend([
            f"resetprop -n {prefix}.fingerprint '{profile.device_fingerprint}'",
            f"resetprop -n {prefix}.id '{profile.build_id}'",
            f"resetprop -n {prefix}.version.incremental '{profile.incremental}'",
            f"resetprop -n {prefix}.version.security_patch '{profile.security_patch}'",
        ])

    desc = f"{profile.product}-user {profile.android_version} {profile.build_id} {profile.incremental} release-keys"
    cmds.extend([
        f"resetprop -n ro.build.product '{profile.device}'",
        f"resetprop -n ro.build.device '{profile.device}'",
        f"resetprop -n ro.build.description '{desc}'",
        "resetprop -n ro.build.tags 'release-keys'",
        "resetprop -n ro.miui.ui.version.name 'V816'",
        "resetprop -n ro.miui.ui.version.code '2'",
        "resetprop -n ro.rom.zone '2'",
        f"resetprop -n ro.product.mod_device '{profile.product}'",
        f"resetprop -n ro.serialno '{profile.serial}'",
        f"resetprop -n ro.boot.serialno '{profile.serial}'",
        f"settings put secure android_id '{profile.android_id}'",
    ])

    script = "; ".join(cmds)
    res = subprocess.run(base + ["shell", f"su -c \"{script}\""], capture_output=True, text=True, timeout=30)
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or res.stdout.strip() or f"adb exit {res.returncode}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Xiaomi device simulator & Waydroid tester")
    parser.add_argument(
        "--preset",
        choices=sorted(config.DEVICE_PRESETS),
        default=config.DEFAULT_PRESET,
        help="Pilih preset perangkat (default: 15t_pro)",
    )
    parser.add_argument(
        "--apply-waydroid",
        action="store_true",
        help="Terapkan profil (tanpa merusak HAL/SDK Waydroid) ke Waydroid yang sedang berjalan",
    )
    parser.add_argument("-s", "--serial", default="", help="Target ADB serial (opsional)")
    args = parser.parse_args()

    profile = create_device_profile(args.preset)
    print(profile.summary())
    if args.apply_waydroid:
        apply_to_waydroid(profile, serial=args.serial)
        print("\n✅ Profil berhasil diterapkan ke Waydroid (live resetprop + android_id + serialno).")


if __name__ == "__main__":
    main()
