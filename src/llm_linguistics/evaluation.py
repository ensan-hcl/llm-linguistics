import math
from collections import defaultdict
from collections.abc import Mapping, Sequence
from statistics import mean

from .collection import Response
from .data import Run


def evaluate(
    run: Run,
    responses: Sequence[Response],
    predictions: Mapping[str, Mapping[str, float]],
    *,
    allow_partial: bool = False,
    description_bits: Mapping[str, float] | None = None,
) -> dict:
    request_ids = {request.id for request in run.requests}
    seen = {response.request_id for response in responses}
    if len(seen) != len(responses) or seen - request_ids:
        raise ValueError("Duplicate or unknown response IDs.")
    if not allow_partial and seen != request_ids:
        raise ValueError(f"Run incomplete: {len(seen)}/{len(request_ids)} requests.")
    requests = {request.id: request for request in run.requests}
    judgments: dict[str, list[bool]] = defaultdict(list)
    for response in responses:
        if set(response.answers) != set(requests[response.request_id].item_ids):
            raise ValueError("Response IDs do not match the request.")
        for key, answer in response.answers.items():
            judgments[key].append(answer)
    if not judgments:
        raise ValueError("No judgments collected.")

    item_ids = {item.id for item in run.items}
    rates = {key: mean(values) for key, values in judgments.items()}
    conditions = {item.id: item.condition for item in run.items}
    theories = {}
    if description_bits is not None and (
        set(description_bits) != set(predictions)
        or any(not math.isfinite(bits) or bits < 0 for bits in description_bits.values())
    ):
        raise ValueError("Description lengths must be finite, nonnegative, and cover each theory.")

    def score(keys: Sequence[str], values: Mapping[str, float]) -> dict:
        # Accuracy and Brier weight sentences equally; coding cost counts observations.
        likelihoods = [
            values[key] if answer else 1 - values[key] for key in keys for answer in judgments[key]
        ]
        residual_bits = None if 0 in likelihoods else -sum(math.log2(p) for p in likelihoods)
        return {
            "residual_bits": residual_bits,
            "zero_probability_judgments": likelihoods.count(0),
            "items": len(keys),
            "judgments": sum(len(judgments[key]) for key in keys),
            "accuracy": mean(
                mean((values[key] >= 0.5) == y for y in judgments[key]) for key in keys
            ),
            "brier": mean(mean((values[key] - y) ** 2 for y in judgments[key]) for key in keys),
        }

    for name, values in predictions.items():
        if set(values) != item_ids:
            raise ValueError(f"{name}: prediction IDs must match the complete item set.")
        if any(
            not isinstance(p, (int, float)) or not math.isfinite(p) or not 0 <= p <= 1
            for p in values.values()
        ):
            raise ValueError(f"{name}: predictions must be probabilities in [0, 1].")

        overall = score(list(rates), values)
        if description_bits is not None:
            cost = overall["residual_bits"]
            overall["description_bits"] = description_bits[name]
            overall["total_bits"] = None if cost is None else description_bits[name] + cost
        theories[name] = {
            **overall,
            "by_condition": {
                condition: score([key for key in rates if conditions[key] == condition], values)
                for condition in sorted({conditions[key] for key in rates})
            },
        }
    return {
        "coverage": {
            "requests": len(seen),
            "expected_requests": len(request_ids),
            "items": len(rates),
            "expected_items": len(item_ids),
            "judgments": sum(map(len, judgments.values())),
            "expected_judgments": len(item_ids) * run.repeats,
        },
        "items": {
            key: {"n": len(judgments[key]), "grammaticality": rates[key]} for key in sorted(rates)
        },
        "theories": theories,
    }
