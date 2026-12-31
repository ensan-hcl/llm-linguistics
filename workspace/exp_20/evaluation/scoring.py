from collections.abc import Sequence
from math import fsum, log2

from ..experiment.observations import Counts


def consensus_errors(counts: Counts, outputs: Sequence[bool]) -> set[str]:
    return {
        text
        for (text, votes), output in zip(counts.items(), outputs, strict=True)
        if len(votes) == 1 and not votes[output]
    }


def training_cost(size: int, counts: Counts, outputs: Sequence[bool]) -> float:
    residual = []
    for (text, votes), output in zip(counts.items(), outputs, strict=True):
        if type(output) is not bool or not votes[output]:
            raise ValueError(f"The model misses an observed judgment for {text!r}.")
        if len(votes) > 1:
            residual.append(-log2(votes[output] / votes.total()))
    return round(size + fsum(residual) / 8, 6)
