"""Access-token and destination-validation primitives."""
import hashlib
import ipaddress
import secrets
import socket
from urllib.parse import urlsplit


def new_token():
    return secrets.token_urlsafe(32)


def hash_token(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def public_url_error(url, resolve=False):
    try:
        parts = urlsplit(str(url or ""))
        if parts.scheme not in ("http", "https") or not parts.hostname:
            return "Only HTTP(S) URLs with a host are allowed."
        if parts.username or parts.password:
            return "Credentialed URLs are not allowed."
        if parts.port and parts.port not in (80, 443):
            return "Non-standard destination ports are not allowed."
        host = parts.hostname.rstrip(".").lower()
        if host in ("localhost", "localhost.localdomain") or host.endswith(".localhost"):
            return "Local destinations are not allowed."
        try:
            addresses = [ipaddress.ip_address(host)]
        except ValueError:
            if resolve:
                try:
                    addresses = [ipaddress.ip_address(item[4][0]) for item in socket.getaddrinfo(
                        host, parts.port or (443 if parts.scheme == "https" else 80),
                        type=socket.SOCK_STREAM)]
                except (socket.gaierror, ValueError):
                    return "Destination DNS could not be validated."
            else:
                addresses = []
        if any(not address.is_global for address in addresses):
            return "Private, local, metadata-service, and other non-public addresses are not allowed."
        return None
    except (ValueError, UnicodeError):
        return "Invalid destination URL."


def safe_public_url(url, resolve=False):
    if public_url_error(url, resolve=resolve):
        return ""
    parts = urlsplit(str(url))
    return parts._replace(query="", fragment="").geturl()[:1200]
