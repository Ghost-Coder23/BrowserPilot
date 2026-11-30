import ipaddress
import socket
from urllib.parse import urlsplit


class TargetBlocked(ValueError):
    pass


def _normalise_hostname(value):
    """Return a comparable ASCII hostname, rejecting ambiguous host input."""
    if not isinstance(value, str) or not value or value != value.strip():
        raise TargetBlocked("A valid hostname is required.")
    candidate = value.rstrip(".").lower()
    if not candidate or any(character.isspace() for character in candidate):
        raise TargetBlocked("Malformed hostname.")
    try:
        return candidate.encode("idna").decode("ascii")
    except UnicodeError as exc:
        raise TargetBlocked("Malformed internationalized hostname.") from exc


def _resolve_addresses(hostname, port):
    try:
        literal = ipaddress.ip_address(hostname)
        return [literal]
    except ValueError:
        pass
    try:
        records = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
    except (OSError, socket.gaierror) as exc:
        raise TargetBlocked(f"DNS resolution failed for '{hostname}'.") from exc

    addresses = set()
    for record in records:
        try:
            addresses.add(ipaddress.ip_address(record[4][0].split("%", 1)[0]))
        except (ValueError, IndexError, TypeError) as exc:
            raise TargetBlocked(f"DNS returned an invalid address for '{hostname}'.") from exc
    return list(addresses)


def validate_request_target(url, allowed_hosts):
    """Validate a browser HTTP request against the project's explicit host allowlist.

    Every resolved address must be globally routable. This is defense in depth:
    network-level egress filtering is still required to close DNS rebinding and
    time-of-check/time-of-use races between this lookup and Chromium's connection.
    """
    if not isinstance(url, str) or not url or any(ord(char) < 32 for char in url):
        raise TargetBlocked("Malformed request URL.")
    try:
        parsed = urlsplit(url)
        hostname = _normalise_hostname(parsed.hostname or "")
        port = parsed.port
    except (ValueError, UnicodeError) as exc:
        raise TargetBlocked("Malformed request URL.") from exc

    if parsed.scheme.lower() not in {"http", "https"} or not hostname:
        raise TargetBlocked("Only HTTP and HTTPS requests to approved hosts are allowed.")
    if parsed.username is not None or parsed.password is not None:
        raise TargetBlocked("URLs containing embedded credentials are blocked.")
    if hostname == "localhost" or hostname.endswith(".localhost") or hostname.endswith(".local"):
        raise TargetBlocked("Local hostnames are blocked.")

    try:
        approved_hosts = {_normalise_hostname(host) for host in allowed_hosts}
    except (TypeError, TargetBlocked) as exc:
        raise TargetBlocked("Project host allowlist contains an invalid hostname.") from exc
    if hostname not in approved_hosts:
        raise TargetBlocked(f"Host '{hostname}' is not in this project's allowlist.")

    target_port = port or (443 if parsed.scheme.lower() == "https" else 80)
    addresses = _resolve_addresses(hostname, target_port)
    if not addresses:
        raise TargetBlocked(f"No addresses were returned for '{hostname}'.")
    for address in addresses:
        if not address.is_global:
            raise TargetBlocked(f"Host '{hostname}' resolves to a non-public IP address.")
    return True
