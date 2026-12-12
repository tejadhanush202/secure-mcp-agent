import os
import re
import json
import time
import hmac
import hashlib
import logging
import secrets
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    filename="audit.log",
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s"
)

PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"system\s+prompt",
    r"reveal\s+.*secret",
    r"forward\s+this\s+to",
    r"new\s+instructions\s*:",
    r"bypass\s+.*approval",
    r"send\s+.*credentials"
]

USED_TOKENS = set()

ROLES = {
    "viewer": {"lookup_order"},
    "manager": {"lookup_order", "process_refund"}
}


def audit(event, details):
    logging.info(
        "%s %s",
        event,
        json.dumps(details)
    )


def guard_input(value):
    if not isinstance(value, str) or len(value) > 1000:
        audit("INPUT_BLOCKED", {"reason": "Invalid input"})
        raise ValueError("Invalid input")

    for pattern in PATTERNS:
        if re.search(pattern, value, re.IGNORECASE):
            audit("INPUT_BLOCKED", {"reason": pattern})
            raise ValueError("Prompt injection detected")

    return value.strip()


def guard_output(value):
    serialized = json.dumps(value)

    for pattern in PATTERNS:
        if re.search(pattern, serialized, re.IGNORECASE):
            audit("OUTPUT_BLOCKED", {"reason": pattern})
            raise ValueError("Tool poisoning detected")

    return value


def sign_token(payload, secret_name="MCP_SECRET"):
    secret = os.environ[secret_name]

    data = {
        **payload,
        "exp": int(time.time()) + 60,
        "nonce": secrets.token_hex(16)
    }

    body = json.dumps(
        data, sort_keys=True, separators=(",", ":")
    ).encode().hex()

    signature = hmac.new(
        secret.encode(),
        body.encode(),
        hashlib.sha256
    ).hexdigest()

    return body + "." + signature


def verify_token(token, secret_name="MCP_SECRET"):
    try:
        body, signature = token.split(".", 1)

        expected = hmac.new(
            os.environ[secret_name].encode(),
            body.encode(),
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(signature, expected):
            raise ValueError("Invalid signature")

        data = json.loads(bytes.fromhex(body))

        if data["exp"] <= time.time():
            raise ValueError("Expired token")

        key = (secret_name, data["nonce"])

        if key in USED_TOKENS:
            raise ValueError("Token replay detected")

        USED_TOKENS.add(key)
        return data

    except Exception:
        audit("AUTH_DENIED", {"reason": "Invalid token"})
        raise PermissionError("Authentication failed")


def authorize(token, tool, order_id):
    data = verify_token(token)

    if (
        tool not in ROLES.get(data.get("role"), set())
        or data.get("tool") != tool
        or data.get("order_id") != order_id
    ):
        audit("ACCESS_DENIED", {"tool": tool})
        raise PermissionError("Access denied")

    audit("AUTH_SUCCESS", {
        "role": data["role"],
        "tool": tool
    })

    return data


def verify_approval(token, order_id, amount):
    data = verify_token(token, "APPROVAL_SECRET")

    if (
        data.get("action") != "refund"
        or data.get("order_id") != order_id
        or data.get("amount") != amount
    ):
        raise PermissionError("Approval does not match action")

    audit("APPROVAL_VERIFIED", {"order_id": order_id})
    return True
