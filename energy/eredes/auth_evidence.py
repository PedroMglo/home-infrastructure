"""Summarize private browser HAR authentication evidence without printing secrets.

No network, authentication, energy extraction or token verification is performed.
Only explicitly known E-REDES authentication/data endpoint paths are admitted.
"""

import argparse
import base64
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

HOST = "balcaodigital.e-redes.pt"
PATHS = {
    "/session", "/ms/auth/auth/signin", "/ms/auth/auth/signout",
    "/ms/auth/user/get", "/ms/auth/auth/token-check",
    "/ms/auth/reserved-area-token/validation", "/ms/reading/data-usage/edm/get",
}
JWT = re.compile(r"(?<![A-Za-z0-9_-])eyJ[A-Za-z0-9_-]{1,2048}\.[A-Za-z0-9_-]{1,8192}\.[A-Za-z0-9_-]{1,2048}(?![A-Za-z0-9_-])")


def _json_body(response):
    content = response.get("content", {})
    raw = content.get("text", "")
    if not isinstance(raw, str) or len(raw) > 2_000_000:
        return None
    try:
        if content.get("encoding") == "base64":
            raw = base64.b64decode(raw, validate=True).decode("utf-8")
        return json.loads(raw)
    except (ValueError, UnicodeError):
        return None


def _time(value):
    if not isinstance(value, str):
        return None
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return result.isoformat() if result.tzinfo else None
    except ValueError:
        return None


def summarize(har):
    observations = []
    token_fingerprints = set()
    lifetimes = set()
    for entry in har.get("log", {}).get("entries", []):
        request, response = entry.get("request", {}), entry.get("response", {})
        try:
            url = urlsplit(request.get("url", ""))
            allowed = url.scheme == "https" and url.hostname == HOST and url.port in (None, 443)
        except ValueError:
            continue
        if not allowed or url.path not in PATHS:
            continue
        method, status = request.get("method"), response.get("status")
        if method not in ("GET", "POST") or type(status) is not int:
            continue
        headers = response.get("headers", [])
        recaptcha = any(isinstance(h.get("name"), str) and h["name"].lower() == "recaptcha" for h in headers)
        item = {"at": _time(entry.get("startedDateTime")), "path": url.path,
                "method": method, "http_status": status, "recaptcha_header_present": recaptcha}
        body = _json_body(response)
        if url.path == "/session" and isinstance(body, dict) and type(body.get("token")) is bool:
            item["session_active_reported"] = body["token"]
        if url.path == "/ms/auth/auth/signin" and isinstance(body, dict):
            envelope = body.get("Body")
            if isinstance(envelope, dict) and type(envelope.get("Success")) is bool:
                item["signin_success_reported"] = envelope["Success"]
        observations.append(item)
        # Inspect only authentication responses, never HAR request passwords or
        # data responses. Cookies/claims are never copied to the report.
        if url.path not in ("/session", "/ms/auth/auth/signin"):
            continue
        texts = [h.get("value", "") for h in headers if str(h.get("name", "")).lower() == "set-cookie"]
        texts.append(json.dumps(body) if body is not None else "")
        for raw in texts:
            if not isinstance(raw, str):
                continue
            for match in JWT.finditer(raw):
                token = match.group()
                token_fingerprints.add(hashlib.sha256(token.encode()).digest())
                try:
                    payload = token.split(".")[1]
                    claims = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
                    if not isinstance(claims, dict):
                        continue
                    issued, expires = claims.get("iat"), claims.get("exp")
                    if type(issued) is int and type(expires) is int and 0 < expires - issued <= 31_536_000:
                        lifetimes.add(expires - issued)
                except (ValueError, UnicodeError):
                    continue
    return {
        "contract": "eredes.auth-evidence/1",
        "observations": observations,
        "observed_distinct_auth_response_jwts": len(token_fingerprints),
        "unverified_jwt_lifetimes_seconds": sorted(lifetimes),
        "limits": ["JWT claims are unverified metadata, not proof of authentication",
                   "HAR may omit cookies/tokens; absence does not prove no refresh token",
                   "HTTP 200 alone does not establish a successful data export",
                   "No autonomous or post-expiry success is inferred"],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("har", type=Path, help="Private HAR file; never commit it")
    args = parser.parse_args()
    try:
        if args.har.stat().st_size > 64 * 1024 * 1024:
            raise ValueError()
        result = summarize(json.loads(args.har.read_text()))
    except (OSError, ValueError, TypeError, AttributeError, KeyError):
        parser.exit(2, "Unable to read valid bounded HAR; no private content printed.\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
