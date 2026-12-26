"""The five stages, in the order a plant goes through them."""

from dataclasses import dataclass
from typing import Final


@dataclass(frozen=True)
class Stage:
    key: str
    name: str
    looks_like: str


STAGES: Final = (
    Stage("empty_pod", "Empty", "A closed lid or an empty basket: nothing is planted"),
    Stage("pod", "Sown", "A plug of substrate with nothing showing yet"),
    Stage("germination", "Sprouting", "The first small leaves are out of the plug"),
    Stage("young", "Young", "Open leaves, with the tray still visible around them"),
    Stage("Ready", "Ready", "A full head that hides its pod"),
)
KEYS: Final = tuple(stage.key for stage in STAGES)
SOMETHING_ELSE: Final = "something_else"
ANSWERS: Final = (*KEYS, SOMETHING_ELSE)
