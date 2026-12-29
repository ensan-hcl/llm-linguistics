from collections import defaultdict
from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass

from .chart import Rule


@dataclass(frozen=True)
class Quotient:
    rules: dict[str, list[Rule]]
    lexicon: dict[str, frozenset[str]]
    aliases: dict[str, str]
    dead: tuple[str, ...]
    unreachable: tuple[str, ...]


def _productive(
    rules: Mapping[str, Sequence[Rule]], lexicon: Mapping[str, Collection[str]]
) -> set[str]:
    productive: set[str] = set()
    waiting: dict[str, list[int]] = defaultdict(list)
    missing: list[set[str]] = []
    owners: list[str] = []
    for owner, alternatives in rules.items():
        for rhs in alternatives:
            if any(
                symbol not in rules and symbol.startswith("@") and not lexicon.get(symbol[1:])
                for symbol in rhs
            ):
                continue
            needed = {symbol for symbol in rhs if symbol in rules}
            if not needed:
                productive.add(owner)
            slot = len(missing)
            owners.append(owner)
            missing.append(needed)
            for symbol in needed:
                waiting[symbol].append(slot)
    agenda = list(productive)
    while agenda:
        distinct = agenda.pop()
        for slot in waiting[distinct]:
            missing[slot].remove(distinct)
            owner = owners[slot]
            if not missing[slot] and owner not in productive:
                productive.add(owner)
                agenda.append(owner)
    return productive


def _terminal_values(symbol: str, lexicon: Mapping[str, Collection[str]]) -> frozenset[str]:
    return (
        frozenset(lexicon.get(symbol[1:], ())) if symbol.startswith("@") else frozenset((symbol,))
    )


def quotient(
    rules: Mapping[str, Sequence[Rule]], lexicon: Mapping[str, Collection[str]], root: str = "ROOT"
) -> Quotient:
    """Prune useless productions and merge structurally equivalent nonterminals."""
    if root not in rules:
        raise ValueError(f"Root is not a nonterminal: {root}")
    productive = _productive(rules, lexicon)
    reachable: dict[str, list[Rule]] = {}
    terminal_groups: dict[frozenset[str], set[str]] = defaultdict(set)
    if root in productive:
        agenda = [root]
        while agenda:
            owner = agenda.pop()
            if owner in reachable:
                continue
            alternatives = []
            for rhs in rules[owner]:
                terminals = {symbol for symbol in rhs if symbol not in rules}
                children = set(rhs).difference(terminals)
                values = {symbol: _terminal_values(symbol, lexicon) for symbol in terminals}
                if not children <= productive or not all(values.values()):
                    continue
                alternatives.append(rhs)
                agenda.extend(sorted(children - reachable.keys()))
                for symbol, forms in values.items():
                    terminal_groups[forms].add(symbol)
            reachable[owner] = alternatives
    else:
        reachable[root] = []

    terminal_aliases = {
        symbol: min(group, key=lambda item: (item.startswith("@"), item))
        for group in terminal_groups.values()
        for symbol in group
    }
    parts = dict.fromkeys(reachable, 0)
    while True:
        signatures: dict[tuple, int] = {}
        refined = {}
        for owner, alternatives in sorted(reachable.items()):
            signature = (
                parts[owner],
                frozenset(
                    tuple(
                        ("N", parts[s]) if s in parts else ("T", terminal_aliases[s]) for s in rhs
                    )
                    for rhs in alternatives
                ),
            )
            refined[owner] = signatures.setdefault(signature, len(signatures))
        if len(signatures) == len(set(parts.values())):
            break
        parts = refined

    representatives = {parts[root]: root}
    for owner in sorted(reachable):
        representatives.setdefault(parts[owner], owner)
    aliases = {owner: representatives[group] for owner, group in parts.items()}
    symbols = terminal_aliases | aliases
    reduced = {
        owner: sorted({tuple(symbols[symbol] for symbol in rhs) for rhs in reachable[owner]})
        for owner in representatives.values()
    }
    active_lexicon = {
        name[1:]: _terminal_values(name, lexicon)
        for name in sorted(set(terminal_aliases.values()))
        if name.startswith("@")
    }
    return Quotient(
        reduced,
        active_lexicon,
        {lhs: rhs for lhs, rhs in aliases.items() if lhs != rhs},
        tuple(sorted(rules.keys() - productive)),
        tuple(sorted(productive - reachable.keys())),
    )
