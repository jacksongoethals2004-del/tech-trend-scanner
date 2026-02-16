"""Base collector interface and shared data structures."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import List
import time


@dataclass
class RawSignal:
    """A single piece of data from any source."""
    title: str
    url: str
    source: str
    timestamp: datetime
    text: str = ""
    score: int = 0
    metadata: dict = field(default_factory=dict)


class BaseCollector(ABC):
    """All collectors must implement collect()."""

    @abstractmethod
    def collect(self) -> List[RawSignal]:
        pass

    def _rate_limit_pause(self, seconds: float = 1.0):
        time.sleep(seconds)
