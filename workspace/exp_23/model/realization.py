from itertools import product

Slot = str | tuple[str, ...]


def realize(*slots: Slot, joiner: str = " ") -> tuple[str, ...]:
    """Enumerate ordered realizations; an empty alternative leaves its slot unpronounced."""
    alternatives = ((slot,) if isinstance(slot, str) else slot for slot in slots)
    return tuple(
        joiner.join(part for part in sequence if part) for sequence in product(*alternatives)
    )
