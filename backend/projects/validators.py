import ipaddress
import re
from urllib.parse import urlsplit

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import URLValidator
from rest_framework.exceptions import ValidationError

_url_validator = URLValidator(schemes=["http", "https"])
_hostname_label = re.compile(r"^(?!-)[a-zA-Z0-9-]{1,63}(?<!-)$")


def validate_target_url(value):
    """Syntactic validation only. The browser worker must re-check DNS/IPs on every request."""
    try:
        _url_validator(value)
        parsed = urlsplit(value)
    except (DjangoValidationError, ValueError):
        raise ValidationError("Enter a valid HTTP or HTTPS application URL.")
    if parsed.username or parsed.password:
        raise ValidationError("Application URLs must not contain embedded credentials.")
    hostname = (parsed.hostname or "").rstrip(".").lower()
    if not hostname:
        raise ValidationError("The application URL must include a hostname.")
    if hostname == "localhost" or hostname.endswith(".localhost") or hostname.endswith(".local"):
        raise ValidationError("Localhost and .local targets are not allowed.")
    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        labels = hostname.split(".")
        if len(labels) < 2 or any(not _hostname_label.fullmatch(label) for label in labels):
            raise ValidationError("Enter a valid public hostname.")
    else:
        if not address.is_global:
            raise ValidationError("Private, loopback, link-local and reserved IP targets are not allowed.")
    return hostname


def validate_allowed_hostname(value):
    value = value.strip().lower().rstrip(".")
    if not value or "/" in value or ":" in value or "@" in value:
        raise ValidationError("Enter a hostname only, without a scheme, path or port.")
    try:
        address = ipaddress.ip_address(value)
    except ValueError:
        labels = value.split(".")
        if len(labels) < 2 or any(not _hostname_label.fullmatch(label) for label in labels):
            raise ValidationError("Enter a valid hostname.")
    else:
        if not address.is_global:
            raise ValidationError("Only public IP addresses may be allowlisted.")
    return value
