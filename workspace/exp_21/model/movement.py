from dataclasses import dataclass
from enum import StrEnum

from llm_linguistics.chart import Derivation, Rule


class Site(StrEnum):
    UPPER = "upper"
    LOWER = "lower"


@dataclass(frozen=True, slots=True)
class Chain:
    name: str
    pronounced_at: Site

    def occurrence(self, site: Site, slot: str) -> str:
        return f"COPY_{self.name}_{site.value.upper()}_{slot}"

    def merge(self, rules: dict[str, list[Rule]], site: Site, slot: str, *material: Rule) -> str:
        node = self.occurrence(site, slot)
        if site is self.pronounced_at and not material:
            raise ValueError(f"The pronounced copy of {self.name} needs a realization.")
        rules.setdefault(node, []).extend(material if site is self.pronounced_at else ((),))
        return node

    def spell_out(self, frame: str, material: str) -> str:
        if not material or any(frame.count(f"{{{site}}}") != 1 for site in Site):
            raise ValueError(
                "Use nonempty copy material and one slot each for {upper} and {lower}."
            )
        return (
            " ".join(
                frame.format(
                    **{site: material if site is self.pronounced_at else "" for site in Site}
                ).split()
            )
            .replace(" ?", "?")
            .replace(" 。", "。")
            .replace(" ？", "？")
        )


EN_OPERATOR = Chain("EN_OPERATOR", Site.UPPER)
EN_THEME = Chain("EN_THEME", Site.UPPER)
JA_OPERATOR = Chain("JA_OPERATOR", Site.LOWER)
JA_THEME = Chain("JA_THEME", Site.UPPER)
JA_RELATIVE = Chain("JA_RELATIVE", Site.UPPER)
CHAINS = {
    chain.name.lower(): chain
    for chain in (EN_OPERATOR, EN_THEME, JA_OPERATOR, JA_THEME, JA_RELATIVE)
}


def linked_occurrences(tree: Derivation) -> list[dict]:
    """Resolve matching occurrences in the smallest projection containing both sites."""
    links = []

    def match(node: Derivation) -> list[tuple[str, Site, str, Derivation]]:
        pending = [copy for child in node.children for copy in match(child)]
        for chain in CHAINS.values():
            for site in Site:
                prefix = chain.occurrence(site, "")
                if node.symbol.startswith(prefix):
                    pending.append((chain.name, site, node.symbol.removeprefix(prefix), node))
            upper = [copy for copy in pending if copy[0] == chain.name and copy[1] is Site.UPPER]
            lower = [copy for copy in pending if copy[0] == chain.name and copy[1] is Site.LOWER]
            if len(upper) != 1 or not lower:
                continue
            occurrences = []
            for _, site, slot, copy in (*upper, *lower):
                occurrences.append(
                    {
                        "site": site,
                        "slot": slot,
                        "offsets": [copy.start, copy.end],
                        "pronounced": site is chain.pronounced_at,
                    }
                )
            links.append({"chain": chain.name, "projection": node.symbol, "copies": occurrences})
            pending = [copy for copy in pending if copy[0] != chain.name]
        return pending

    match(tree)
    return links
