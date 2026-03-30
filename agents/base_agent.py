"""Base agent abstraction."""

from abc import ABC, abstractmethod


class BaseAgent(ABC):
    """Defines a minimal interface for all agents."""

    @abstractmethod
    def run(self, *args, **kwargs):
        """Execute the agent logic."""
        raise NotImplementedError
