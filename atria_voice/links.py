# FILE: atria_voice/links.py  (Raju)
# What it does : Turns what someone typed into a safe website link, or stops with a plain message. Pure Python, no installs.

import ipaddress
import socket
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
        if not address.is_global:  # home network, this computer, cloud-internal (169.254.x.x), reserved
            raise SystemExit("Private and local addresses are not allowed.")
    except ValueError:
        if host == "localhost" or host.endswith((".local", ".internal")):
            raise SystemExit("Private and local addresses are not allowed.")
        # A public-looking name can point at a private address (a DNS trick). Look where it really goes.
        # shortcut: checked once here; the browser looks the name up again later, so a name that changes its answer in between could still pass. Upgrade: pin the address.
        try:
            for entry in socket.getaddrinfo(host, None):
                ip = ipaddress.ip_address(entry[4][0].split("%")[0])
                if not ip.is_global:  # is_global, not is_reserved: NAT64 addresses (64:ff9b::) from Indian mobile networks are public
                    raise SystemExit("That website points to a private address, so it is not allowed.")
        except socket.gaierror:
            pass  # the name does not resolve here: the browser will say so, nothing private is reached
    if gov_only and not host.endswith((".gov.in", ".nic.in")) and host not in ("gov.in", "nic.in"):
        raise SystemExit("Only government websites (.gov.in or .nic.in) can open while 'Government websites only' is on. Untick it to open any website.")
    return text
