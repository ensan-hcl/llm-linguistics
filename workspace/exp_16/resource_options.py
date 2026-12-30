from functools import cache
from itertools import product
from pathlib import Path

from llm_linguistics.data import read_json

from .proposals import Edit
from .seed.revised import Operation

HERE = Path(__file__).resolve().parent
RESOURCES = HERE / "resources"

ENGLISH = {
    "seed": None,
    "defaults": Edit("productive_nominal_defaults", "resources", (("en_resource", "defaults"),)),
    "paradigms": Edit(
        "productive_regular_verb_paradigms",
        "resources",
        (
            ("en_resource", "paradigms"),
            ("en_inflect", "ed"),
            ("en_inflect", "ing"),
            ("en_inflect", "s"),
        ),
    ),
}
JAPANESE = {
    "seed": None,
    "productive": Edit(
        "productive_na_suffix_classes", "resources", (("ja_resource", "productive"),)
    ),
    "active": Edit(
        "productive_na_suffixes_and_active_stems", "resources", (("ja_resource", "active"),)
    ),
}


def mode(operations: tuple[Operation, ...], language: str) -> str:
    return next((op[1] for op in operations if op[0] == f"{language}_resource"), "seed")


@cache
def path_for(language: str, name: str) -> Path:
    path = RESOURCES / f"{language}_{name}.bin"
    if path.name not in read_json(RESOURCES / "design.json")["members"]:
        raise ValueError(f"Unknown lexical resource: {path.name}.")
    return path


def programs(current: tuple[Edit, ...], operations: tuple[Operation, ...], cycle: int) -> dict:
    previous = mode(operations, "en"), mode(operations, "ja")
    local = tuple(edit for edit in current if edit.family != "resources")
    layouts = list(product(ENGLISH, JAPANESE))
    if cycle > FIRST_RESOURCE_CYCLE:
        # Keep the full factorial comparison at its introduction, then rotate competing
        # macro variants while incremental edits continue from the selected grammar.
        neighbors = [(en, ja) for en, ja in layouts if (en == previous[0]) != (ja == previous[1])]
        offset = (cycle - FIRST_RESOURCE_CYCLE - 1) % len(neighbors)
        layouts = [neighbors[offset], neighbors[(offset + len(neighbors) // 2) % len(neighbors)]]
    return {
        f"resources_{en}_{ja}": local + tuple(edit for edit in (ENGLISH[en], JAPANESE[ja]) if edit)
        for en, ja in layouts
        if (en, ja) != previous
    }


FIRST_RESOURCE_CYCLE = 17
