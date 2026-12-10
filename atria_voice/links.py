# FILE: atria_voice/links.py  (Raju)
# What it does : Turns what someone typed into a safe website link, or stops with a plain message. Pure Python, no installs.

import ipaddress
from urllib.parse import urlparse


def check_url(text, gov_only=False):
    """Make a clean https link from what was typed, or stop with a plain message."""
    text = text.strip()
    if "://" not in text:
        text = "https://" + text
    link = urlparse(text)
    host = (link.hostname or "").lower()
    if link.scheme not in ("http", "https") or not host:
        raise SystemExit("That is not a website link. Example: https://example.gov.in/apply")
    try:  # a bare address like 192.168.1.5 or ::1 must be public
        address = ipaddress.ip_address(host)
        if address.is_private or address.is_loopback or address.is_link_local or address.is_reserved:
            raise SystemExit("Private and local addresses are not allowed.")
    except ValueError:
        if host == "localhost" or host.endswith((".local", ".internal")):
            raise SystemExit("Private and local addresses are not allowed.")
    if gov_only and not host.endswith((".gov.in", ".nic.in")) and host not in ("gov.in", "nic.in"):
        raise SystemExit("Only government websites (.gov.in or .nic.in) can open while 'Government websites only' is on. Untick it to open any website.")
    return text
