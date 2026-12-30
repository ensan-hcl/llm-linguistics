from collections import defaultdict
from pathlib import Path

from .seed.revised import DERIVE, LABELS, ROOT, Operation


def english_source(path: Path, operations: tuple[Operation, ...]) -> str:
    source = path.read_text(encoding="utf-8")
    cfg_lines = []
    forms = []
    add_tags = defaultdict(set)
    remove_tags = defaultdict(set)
    for op, *args in operations:
        if op == "cfg_add":
            head, rule = args
            cfg_lines.append(f"    add({head!r}, {rule!r})")
        elif op == "cfg_remove":
            head, rule = args
            cfg_lines.append(f"    rules[{head!r}].remove({tuple(rule.split())!r})")
        elif op == "en_inflect":
            forms.append(args[0])
        elif op == "en_tag":
            word, label = args
            add_tags[word].add(label)
        elif op == "en_untag":
            word, label = args
            remove_tags[word].add(label)
    if cfg_lines:
        source = source.replace(
            "    return dict(rules)", "\n".join(cfg_lines + ["    return dict(rules)"])
        )
    if not (forms or add_tags or remove_tags):
        return source
    declarations = []
    filters = ["        word = token.lower()", "        tags = self._categories(token, position)"]
    if forms:
        functions = ", ".join(sorted(DERIVE[form].__name__ for form in forms))
        declarations.append(f"from .storage import {functions}")
        initialization = [
            "        self.forms = defaultdict(set)",
            "        for root, categories in self.open.items():",
        ]
        for form in forms:
            function = DERIVE[form].__name__
            labels = tuple(sorted(LABELS[form]))
            initialization.extend(
                (
                    f"            if {ROOT[form]!r} in categories:",
                    f"                self.forms[{function}(root)].update({labels!r})",
                )
            )
        source = source.replace(
            "        self.rules = build_rules()",
            "\n".join(["        self.rules = build_rules()", *initialization]),
        )
        if ("en_resource", "paradigms") in operations:
            filters.extend(
                (
                    "        if word in self.forms and word not in self.open"
                    " and word not in self.closed:",
                    '            tags = {"NAME"} if position and token[0].isupper() else set()',
                )
            )
        filters.append("        tags = tags | self.forms.get(word, set())")
    if add_tags:
        additions = {word: tuple(sorted(labels)) for word, labels in sorted(add_tags.items())}
        declarations.append(f"LEXICAL_ADDITIONS = {additions!r}")
        filters.append("        tags = tags.union(LEXICAL_ADDITIONS.get(word, ()))")
    if remove_tags:
        removals = {word: tuple(sorted(labels)) for word, labels in sorted(remove_tags.items())}
        declarations.append(f"LEXICAL_REMOVALS = {removals!r}")
        filters.append("        tags = tags.difference(LEXICAL_REMOVALS.get(word, ()))")
    anchor = "\nTOKEN = re.compile"
    source = source.replace(anchor, "\n" + "\n".join(declarations) + "\n" + anchor)
    signature = "    def categories(self, token: str, position: int) -> set[str]:"
    return source.replace(
        signature,
        "\n".join(
            [
                signature,
                *filters,
                "        return tags",
                "",
                signature.replace("def categories", "def _categories"),
            ]
        ),
    )


def japanese_source(path: Path, operations: tuple[Operation, ...]) -> str:
    source = path.read_text(encoding="utf-8")
    initialization = []
    guards = []
    for op, *args in operations:
        (value,) = args
        if op == "ja_na":
            initialization += [
                f"        self.na.add({value!r})",
                f"        self.i.discard({value!r})",
            ]
        elif op == "ja_i":
            initialization += [
                f"        self.i.add({value!r})",
                f"        self.na.discard({value!r})",
            ]
        elif op in ("ja_syntax", "ja_morphology"):
            guards.append(value)
        elif op == "ja_resource":
            source = source.replace(
                "min(self.max_stem, boundary), 1, -1", "min(self.max_stem, boundary), 0, -1"
            )
    if initialization:
        source = source.replace(
            "        self.max_stem", "\n".join([*initialization, "        self.max_stem"])
        )
    if guards:
        declarations = "\n".join(f"    re.compile({pattern!r})," for pattern in guards)
        source = source.replace(
            "\n\nclass Japanese:",
            f"\nREVISED_CONSTRAINTS = (\n{declarations}\n)\n\n\nclass Japanese:",
        )
        anchor = "        if not ASSERTION_END.search(text):"
        source = source.replace(
            anchor,
            "\n".join(
                [
                    "        if any(rule.search(text) for rule in REVISED_CONSTRAINTS):",
                    "            return False",
                    anchor,
                ]
            ),
        )
    return source
