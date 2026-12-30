from collections import defaultdict
from itertools import product
from pathlib import Path

from llm_linguistics.chart import Rule


class Syntax:
    """Compile finite feature templates and head-directional predicate frames."""

    def __init__(self, source: Path, *, head_final: bool, **domains: tuple[str, ...]) -> None:
        self.rules: dict[str, list[Rule]] = defaultdict(list)
        self.head_final = head_final
        self.domains = domains
        self.schemas: dict[str, tuple[list[str], str]] = {}
        for section in source.read_text(encoding="utf-8").removeprefix("[").split("\n["):
            header, body = section.split("]\n", 1)
            name, *axes = header.split()
            self.schemas[name] = (axes, body)

    def add(self, head: str, *rhs: str) -> None:
        if rhs not in self.rules[head]:
            self.rules[head].append(rhs)

    def project(self, head: str, predicate: Rule, arguments: Rule) -> None:
        if self.head_final:
            self.add(head, *arguments, *predicate)
        else:
            self.add(head, *predicate, *arguments)

    def expand(self, schema: str, **features: str) -> None:
        axes, body = self.schemas[schema]
        for values in product(*(self.domains[axis] for axis in axes)):
            self.declare(body, **dict(zip(axes, values, strict=True)), **features)

    def expand_phase(self, phase: str) -> None:
        for name in self.schemas:
            if name.startswith(phase + "."):
                self.expand(name)

    def declare(self, source: str, **features: str) -> None:
        for line in source.format_map(features).splitlines():
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            head, arrow, *body = line.split()
            if arrow not in {"->", "=>"}:
                raise ValueError(f"Invalid production: {line}")
            for option in " ".join(body).split("|"):
                if arrow == "=>":
                    predicate, arguments = option.split("/")
                    self.project(head, tuple(predicate.split()), tuple(arguments.split()))
                else:
                    self.add(head, *option.split())

    def modify(self, head: str, *modifier: str, before: bool = False) -> None:
        if before:
            self.add(head, *modifier, head)
        else:
            self.add(head, head, *modifier)

    def coordinate(self, head: str, linker: str) -> None:
        self.add(head, head, linker, head)
