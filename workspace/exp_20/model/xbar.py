from collections import defaultdict
from dataclasses import dataclass
from enum import StrEnum

from llm_linguistics.chart import Rule


class Side(StrEnum):
    BEFORE = "before"
    AFTER = "after"


def attach(core: Rule, dependent: Rule, side: Side) -> Rule:
    return (*dependent, *core) if side is Side.BEFORE else (*core, *dependent)


@dataclass(frozen=True, slots=True)
class Projection:
    """X selects complements, adjuncts expand X-bar, specifiers expand XP."""

    bar: str
    phrase: str
    complement_side: Side = Side.AFTER

    def complement(self, head: str, *dependents: str) -> Rule:
        return attach((head,), dependents, self.complement_side)

    def adjunct(self, *dependent: str, side: Side = Side.BEFORE) -> Rule:
        return attach((self.bar,), dependent, side)

    def specifier(self, *dependent: str, side: Side = Side.BEFORE) -> Rule:
        return attach((self.bar,), dependent, side)

    def bare(self) -> Rule:
        return (self.bar,)


def add_projection(
    rules: dict[str, list[Rule]],
    projection: Projection,
    *,
    heads: tuple[tuple[str, Rule], ...],
    specifiers: tuple[Rule, ...] = ((),),
    before: tuple[Rule, ...] = (),
    after: tuple[Rule, ...] = (),
) -> None:
    rules[projection.bar].extend(
        projection.complement(head, *dependents) for head, dependents in heads
    )
    rules[projection.bar].extend(projection.adjunct(*adjunct) for adjunct in before)
    rules[projection.bar].extend(projection.adjunct(*adjunct, side=Side.AFTER) for adjunct in after)
    rules[projection.phrase].extend(projection.specifier(*specifier) for specifier in specifiers)


def projection_rules() -> dict[str, list[Rule]]:
    return defaultdict(list)
