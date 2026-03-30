"""Base tool abstraction."""

from abc import ABC, abstractmethod


class BaseTool(ABC):
    """Defines minimal safe interface for tools."""

    name: str = "base_tool"

    @abstractmethod
    def execute(self, *args, **kwargs):
        """Execute tool action in a controlled way."""
        raise NotImplementedError
