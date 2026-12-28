import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any


def _unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def parse_json(text: str) -> Any:
    return json.loads(text, object_pairs_hook=_unique_pairs)


def read_json(path: Path) -> Any:
    return parse_json(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # Publish a complete file without ever overwriting an existing observation.
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as file:
        temp = Path(file.name)
        try:
            json.dump(value, file, ensure_ascii=False, indent=2, allow_nan=False)
            file.write("\n")
            file.close()
            os.link(temp, path)
        finally:
            temp.unlink()


@dataclass(frozen=True)
class Item:
    id: str
    sentence: str
    condition: str = ""


@dataclass(frozen=True)
class Request:
    id: str
    trial: int
    item_ids: list[str]
    prompt: str


@dataclass(frozen=True)
class Run:
    model: str
    effort: str
    backend: str
    language: str
    variety: str
    prompt_variant: str
    seed: int
    repeats: int
    batch_size: int
    items: list[Item]
    requests: list[Request]

    def save(self, directory: Path) -> None:
        write_json(directory / "manifest.json", asdict(self))

    @classmethod
    def load(cls, directory: Path) -> "Run":
        data: dict[str, Any] = read_json(directory / "manifest.json")
        data["items"] = [Item(**item) for item in data["items"]]
        data["requests"] = [Request(**request) for request in data["requests"]]
        return cls(**data)


def load_items(path: Path) -> list[Item]:
    return [Item(**item) for item in read_json(path)]


def save_items(path: Path, items: list[Item]) -> None:
    write_json(path, [asdict(item) for item in items])
