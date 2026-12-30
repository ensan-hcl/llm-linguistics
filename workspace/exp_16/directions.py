from pathlib import Path
from time import sleep

from llm_linguistics.data import read_json

from .proposals import FAMILIES, Edit
from .seed.revised import Operation

FIRST_AUTHORED_CYCLE = 22


class IncompatibleRevision(ValueError):
    pass


def draft_for(directory: Path, cycle: int) -> dict | None:
    if cycle < FIRST_AUTHORED_CYCLE:
        return None
    path = directory / "directions" / f"{cycle:02}.json"
    if not path.exists():
        print(f"Cycle {cycle:02}: awaiting a new hypothesis from the preceding errors", flush=True)
    while not path.exists():
        sleep(2)
    draft = read_json(path)
    if draft["previous_cycle"] != cycle - 1 or not draft["hypothesis"] or not draft["evidence"]:
        raise ValueError(f"Missing provenance in {path}.")
    if draft["family"] not in (*FAMILIES, "architecture"):
        raise ValueError(f"Unsupported hypothesis type in {path}.")
    if not draft["operations"]:
        raise ValueError(f"No executable proposal in {path}.")
    return draft


def edit_for(draft: dict) -> Edit:
    return Edit(draft["name"], draft["family"], tuple(tuple(op) for op in draft["operations"]))


def expand_source(source: str, operations: tuple[Operation, ...]) -> str:
    for kind, *args in operations:
        if kind != "source_edit":
            continue
        _, before, after = args
        if source.count(before) != 1:
            raise IncompatibleRevision(f"Source edit needs one matching anchor: {before!r}")
        source = source.replace(before, after, 1)
    return source
