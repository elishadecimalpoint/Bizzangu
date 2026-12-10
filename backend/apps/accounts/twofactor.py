"""TOTP two-factor authentication helpers."""
import base64
import hashlib
import io
import secrets

import pyotp
import qrcode
import qrcode.image.svg

ISSUER = "Bizzangu"


def new_secret() -> str:
    return pyotp.random_base32()


def provisioning_uri(user, secret: str) -> str:
    return pyotp.TOTP(secret).provisioning_uri(name=user.email or user.username, issuer_name=ISSUER)


def qr_svg_data_uri(uri: str) -> str:
    img = qrcode.make(uri, image_factory=qrcode.image.svg.SvgPathImage, box_size=8, border=2)
    buf = io.BytesIO()
    img.save(buf)
    return "data:image/svg+xml;base64," + base64.b64encode(buf.getvalue()).decode()


def verify_code(secret: str, code: str, user_id=None) -> bool:
    """Checks a 6-digit code (one step of clock drift allowed). With user_id, each code
    can only be used once, so a code seen over someone's shoulder can't be replayed."""
    import time

    from django.core.cache import cache

    code = (code or "").replace(" ", "").strip()
    if not secret or not code.isdigit() or len(code) != 6:
        return False
    totp = pyotp.TOTP(secret)
    now = int(time.time())
    for offset in (0, -1, 1):
        at = now + offset * totp.interval
        if secrets.compare_digest(totp.at(at), code):
            if user_id is None:
                return True
            step = at // totp.interval
            key = f"totp-last:{user_id}"
            if cache.get(key, -1) >= step:
                return False
            cache.set(key, step, 300)
            return True
    return False


def _hash(code: str) -> str:
    return hashlib.sha256(code.replace("-", "").strip().upper().encode()).hexdigest()


def make_recovery_codes(n=10):
    codes = [f"{secrets.token_hex(2)}-{secrets.token_hex(2)}".upper() for _ in range(n)]
    return codes, [_hash(c) for c in codes]


def use_recovery_code(user, code: str) -> bool:
    h = _hash(code or "")
    if h in (user.recovery_codes or []):
        user.recovery_codes = [x for x in user.recovery_codes if x != h]
        user.save(update_fields=["recovery_codes"])
        return True
    return False
