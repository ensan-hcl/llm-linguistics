from llm_linguistics.chart import Derivation, derive

from ..model.english import English


def english_tree(grammar: English, text: str) -> dict | None:
    chart = grammar.chart_input(text)
    if chart is None:
        return None
    encoded, tokens, lexicon = chart
    parsed = derive(encoded, grammar.rules, lexicon)
    if parsed is None:
        return None

    positions = {}
    offset = 0
    for index in range(len(tokens) + 1):
        positions[offset] = index
        offset += len(str(index)) + 1

    def describe(node: Derivation) -> dict:
        start = positions[node.start]
        end = positions[node.end]
        if node.children:
            return {
                "category": node.symbol,
                "children": [describe(child) for child in node.children],
            }
        return {"category": node.symbol, "tokens": tokens[start:end]}

    return describe(parsed)
