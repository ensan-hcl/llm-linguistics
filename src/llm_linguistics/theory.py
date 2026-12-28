from collections.abc import Callable, Mapping, Sequence

from .data import Item

Theory = Callable[[str], float]


def predict(items: Sequence[Item], theories: Mapping[str, Theory]) -> dict[str, dict[str, float]]:
    return {
        name: {item.id: theory(item.sentence) for item in items}
        for name, theory in theories.items()
    }
