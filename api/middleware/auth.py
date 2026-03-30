"""Authentication middleware placeholder."""

from starlette.requests import Request


def extract_token(request: Request) -> str | None:
    """Extract bearer token from Authorization header if present."""
    authorization = request.headers.get("Authorization")
    if not authorization:
        return None

    parts = authorization.split(" ", 1)
    if len(parts) != 2 or parts[0].lower() != "bearer":
        return None
    return parts[1]
