import ipaddress
import socket
from urllib.parse import urlsplit


class TargetBlocked(ValueError):
    pass


def validate_request_target(url, allowed_hosts):
    """Validate every browser HTTP request against the project's explicit host allowlist.

    Network-level egress filtering is still required to close DNS rebinding races.
    """
    try:
        parsed = urlsplit(url)
        hostname = (parsed.hostname or "").rstrip(".").lower()
        port = parsed.port
    except ValueError as exc:
        raise TargetBlocked("Malformed request URL.") from exc
    if parsed.scheme not in {"http", "https"} or not hostname:
        raise TargetBlocked("Only HTTP and HTTPS requests to approved hosts are allowed.")
    if parsed.username or parsed.password:
        raise TargetBlocked("URLs containing embedded credentials are blocked.")
    if hostname not in allowed_hosts:
        raise TargetBlocked(f"Host '{hostname}' is not in this project's allowlist.")
    try:
        literal = ipaddress.ip_address(hostname)
        addresses = [literal]
    except ValueError:
        try:
            records = socket.getaddrinfo(hostname, port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
            addresses = list({ipaddress.ip_address(record[4][0]) for record in records})
        except socket.gaierror as exc:
            raise TargetBlocked(f"DNS resolution failed for '{hostname}'.") from exc
    if not addresses:
        raise TargetBlocked(f"No addresses were returned for '{hostname}'.")
    for address in addresses:
        if not address.is_global:
            raise TargetBlocked(f"Host '{hostname}' resolves to a non-public IP address.")
    return True
