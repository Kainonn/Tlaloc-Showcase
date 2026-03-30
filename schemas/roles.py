"""Role schemas placeholders."""

from enum import Enum


class UserRole(str, Enum):
    """Supported roles in early phase."""

    VISITOR = "visitor"
    CLIENT = "client"
    ADMIN = "admin"
    OPERATOR = "operator"
