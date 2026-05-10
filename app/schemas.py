from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any


@dataclass
class Segment:
    start: float | None
    end: float | None
    speaker: str | None
    text: str


@dataclass
class Transcript:
    text: str
    segments: list[Segment]
    source: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "text": self.text,
            "source": self.source,
            "segments": [asdict(segment) for segment in self.segments],
        }

