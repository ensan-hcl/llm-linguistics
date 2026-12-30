import json
import re
import sys
from importlib import import_module
from pathlib import Path

JAPANESE_SCRIPT = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")


class Query:
    def __init__(self) -> None:
        root = Path(__file__).resolve().parent
        rules = json.loads((root / "rules.json").read_bytes())
        self.default: int | None = rules.get("default")
        self.flips = set(rules["flips"])
        self.models = {}
        if self.default is None:
            entrypoints = json.loads((root / "entrypoints.json").read_bytes())
            for language, (module, factory, *args) in entrypoints.items():
                self.models[language] = getattr(import_module(module), factory)(*args)

    def __call__(self, text: str) -> int:
        prediction = self.default
        if prediction is None:
            language = "ja" if JAPANESE_SCRIPT.search(text) else "en"
            prediction = int(self.models[language].accepts(text))
        return prediction ^ (text in self.flips)


if __name__ == "__main__":
    print(Query()(sys.argv[1]))
