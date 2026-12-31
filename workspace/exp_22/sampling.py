import random
from collections import Counter
from itertools import combinations

from llm_linguistics.data import Item

from .grammar import GROUPS, structural
from .lexicon import ADJECTIVES, CLASSIFIER, INTRANSITIVE, NAMES, OBJECTS, PEOPLE, PLACES, TIMES

# A pair is a diagnostic contrast; neither orientation is used as a judgment.
PAIRS = {
    "nominal": (
        ("{s}看了{q}{c}{o}。", "{s}看了{q}{wrong}{o}。"),
        ("{s}拿了那{c}{o}。", "{s}拿了那{q}{o}。"),
        ("{s}改了{b}的{o}。", "{s}改了{b}{o}的。"),
        ("{s}喜欢{place}的{a}的{o}。", "{s}喜欢{place}的的{o}。"),
        ("{q}位{s}回来了。", "{q}把{s}回来了。"),
        ("{s}找到了那{c}{o}。", "{s}找到了那{c}。"),
    ),
    "relative": (
        ("{b}看了{s}写的报告。", "{b}看了{s}写报告的报告。"),
        ("{s}整理了{b}在{place}看的{o}。", "{s}整理了{b}在{place}的看{o}。"),
        ("看{q}{c}{o}的{s}回来了。", "看{q}{c}{o}{s}回来了。"),
        ("{s}修好了{b}没看的{o}。", "{s}修好了的{b}没看{o}。"),
        ("{b}拿走了{s}昨天在{place}写的报告。", "{b}拿走了{s}昨天在{place}写了报告的报告。"),
        ("{s}看完的{o}放在桌上。", "{s}看完{o}的{o}放在桌上。"),
    ),
    "word-order": (
        ("{t}{s}看了{q}{c}{o}。", "看了{t}{s}{q}{c}{o}。"),
        ("{o}，{s}已经看完了。", "{o}，已经{b}{s}看完了。"),
        ("{b}给{s}那{c}{o}。", "{b}给那{c}{o}{s}。"),
        ("{t}在{place}看了那{c}{o}。", "{t}在看了{place}那{c}{o}。"),
        ("{b}正在整理{q}{c}{o}。", "{b}整理正在{q}{c}{o}。"),
        ("给{s}拿来了{q}{c}{o}。", "给拿来了{s}{q}{c}{o}。"),
    ),
    "question": (
        ("{s}在{place}看什么？", "什么{s}在{place}看？"),
        ("{s}为什么在{place}{i}？", "{s}为什么在{place}{i}吗？"),
        ("谁{t}打印了{q}{c}{o}？", "谁{t}打印了{q}{c}{o}呢吗？"),
        ("{b}看不看{s}的{o}？", "{b}看不看{s}的{o}吗？"),
        ("{s}在哪儿休息？", "{s}在哪儿吗休息？"),
        ("{s}拿了哪{c}{o}？", "{s}拿了哪{wrong}{o}？"),
    ),
    "ba-bei": (
        ("{b}把{q}{c}{o}看完了。", "{b}把{q}{c}{o}看。"),
        ("{o}被{s}拿走了。", "{o}被拿走了{s}。"),
        ("{s}把{q}{c}{o}放在{place}。", "{s}在{place}把放{q}{c}{o}。"),
        ("那{c}{o}被放在{place}了。", "那{c}{o}放在被{place}了。"),
        ("{s}把{q}{c}{o}给{b}了。", "{s}把{q}{c}{o}给了了{b}。"),
        ("那{c}{o}被{s}弄坏了。", "那{c}{o}被{s}坏了弄。"),
    ),
    "aspect": (
        ("{s}已经看过那{c}{o}了。", "{s}已经过看那{c}{o}了。"),
        ("{s}没看过{b}的{o}。", "{s}没看了{b}的{o}。"),
        ("{s}在{place}等着{b}。", "{s}在{place}着等{b}。"),
        ("{s}在{place}{i}了{q}个小时。", "{s}在{place}{i}{q}个了小时。"),
        ("{s}正在{place}看{o}。", "{s}正在看着了{o}的{place}。"),
        ("{s}看完了{q}{c}{o}。", "{s}看完过着{q}{c}{o}。"),
    ),
    "negation": (
        ("{b}不能在{place}{i}。", "{b}不能在{place}不了{i}。"),
        ("{s}对{q}{c}{o}一点也不紧张。", "{s}对{q}{c}{o}一点也紧张不。"),
        ("{place}里没有{q}{c}{o}。", "{place}里有没{q}{c}{o}。"),
        ("{s}没在{place}看那{c}{o}。", "{s}在没{place}看那{c}{o}。"),
        ("{s}还没看完{b}的{o}。", "{s}还没了看完{b}的{o}。"),
        ("{s}不是{b}的老师。", "{s}是没{b}的老师。"),
    ),
    "complement": (
        ("{b}知道{s}昨天在{place}{i}。", "{b}知道{s}昨天{i}在的{place}。"),
        ("{b}问{s}什么时候在{place}{i}。", "{b}问{s}什么时候吗在{place}{i}。"),
        ("{s}把{o}洗得很干净。", "{s}把{o}得洗很干净。"),
        ("{b}在{place}笑得很高兴。", "{b}在{place}笑的很高兴。"),
        ("{s}去{place}看{o}。", "{s}去{place}看了了{o}。"),
        ("{b}觉得{s}在{place}看过{o}。", "{b}觉得{s}在{place}过看{o}。"),
    ),
    "adverbial": (
        ("{b}{t}在{place}看{o}。", "{b}在{place}看{t}{o}了。"),
        ("{s}在{place}给{b}看{o}。", "{s}给在{place}{b}看{o}。"),
        ("{s}是{t}在{place}看{o}的。", "{s}{t}的在{place}是看{o}。"),
        ("{b}在{place}{i}。", "{b}在{i}{place}了。"),
        ("{s}把那{c}{o}放在{place}了。", "{s}把那{c}{o}在放{place}了。"),
        ("{t}{place}很{a}。", "{t}很{place}{a}。"),
    ),
}

# Later cycles stress interactions that rarely appeared in the first panel.
LATE_PAIRS = {
    "nominal": (
        ("{s}先拿那{c}，再拿这{c}。", "{s}先拿那，{c}再拿这{c}。"),
        ("{b}要那{c}，{s}要这{c}。", "{b}要那的{c}，{s}要这的{c}。"),
        ("{b}看了{place}里的{q}{c}{o}。", "{b}看了{place}里{c}{q}的{o}。"),
        ("{b}整理了{place}里那{q}{c}{o}。", "{b}整理了{place}里那{q}{wrong}{o}。"),
    ),
    "relative": (
        ("{s}看了{b}已经看过的{o}。", "{s}看了{b}已经看过{o}的{o}。"),
        ("{s}找到{b}在{place}没看完的{o}。", "{s}找到{b}在{place}的没看完{o}。"),
        ("{s}看了{b}昨天整理的{q}{c}{o}。", "{s}看了{b}昨天整理{q}{c}的{o}。"),
        ("{b}的学生看了{s}写的报告。", "{b}的学生看了{s}写的的报告。"),
    ),
    "word-order": (
        ("这{c}{o}，{s}已经在{place}看过了。", "这{c}{o}，已经在{s}{place}看过了。"),
        ("{s}刚给{b}拿来{q}{c}{o}。", "{s}刚把{b}拿来给{q}{c}{o}。"),
        ("在{place}，{s}先看完了{q}{c}{o}。", "在{place}，完{s}先看了{q}{c}{o}。"),
        ("{b}给了{s}一{c}{o}。", "{b}了给{s}一{c}{o}。"),
    ),
    "question": (
        ("{s}在{place}把哪{c}{o}看完了？", "{s}在{place}把哪{c}{o}看完了呢吗？"),
        ("{b}为什么没在{place}看完{o}？", "{b}为什么吗没在{place}看完{o}？"),
        ("那{c}{o}是谁在{place}找到的？", "那{c}{o}是吗谁在{place}找到的？"),
        ("{s}把{b}的{o}放在哪儿？", "{s}把{b}的{o}放在哪儿吗？"),
    ),
    "ba-bei": (
        ("那{c}{o}被放在{place}了。", "那{c}{o}被在{place}放被了。"),
        ("{s}没把{b}的{o}拿到{place}。", "{s}把没{b}的{o}拿到{place}。"),
        ("{b}的{o}被{s}在{place}拿走了。", "{b}的{o}被{s}在拿走了{place}。"),
        ("{s}把{q}{c}{o}放到{place}去了。", "{s}把{q}{c}{o}到放{place}去了。"),
    ),
    "aspect": (
        ("{s}在{place}看过{q}{c}{o}。", "{s}在{place}看着过{q}{c}{o}。"),
        ("{s}已经在{place}{i}了{q}个小时。", "{s}已经在{place}了{i}{q}个小时。"),
        ("{b}一边看{o}一边等着{s}。", "{b}一边看着了{o}一边等{s}。"),
        ("{s}正在{place}整理{b}的{o}。", "{s}正在{place}整理完过{b}的{o}。"),
    ),
    "negation": (
        ("{s}没有在{place}看完{q}{c}{o}。", "{s}有没在{place}看完{q}{c}{o}。"),
        ("{b}在{place}也没找到{s}的{o}。", "{b}在{place}找到也没{s}的{o}。"),
        ("{s}还没把那{c}{o}放在{place}。", "{s}还把没那{c}{o}放在{place}。"),
        ("{s}不想在{place}{i}。", "{s}想不了在{place}{i}。"),
    ),
    "complement": (
        ("{b}问{s}那{c}{o}放在哪儿了。", "{b}问{s}那{c}{o}放在了哪儿吗。"),
        ("{s}在{place}等{b}，等得有点着急。", "{s}在{place}等{b}，得等有点着急。"),
        ("{b}在{place}看{o}看得很认真。", "{b}在{place}看得看{o}很认真。"),
        ("{s}要去{place}拿{q}{c}{o}。", "{s}要拿去{q}{c}{o}{place}。"),
    ),
    "adverbial": (
        ("{s}把{o}放在{place}，然后回来了。", "{s}把{o}在放{place}，然后回来了。"),
        ("{s}在{place}和{b}看了{o}。", "{s}和在{place}{b}看了{o}。"),
        ("{s}是跟{b}一起去{place}的。", "{s}是跟{b}的去一起{place}。"),
        ("{s}在{place}外面等{b}。", "{s}外面在等{place}{b}。"),
    ),
}

CLASSIFIED = tuple(
    (classifier, noun)
    for classifier, nouns in CLASSIFIER.items()
    for noun in nouns
    if noun in OBJECTS
)
FAMILIES = tuple(PAIRS)


def context(rng: random.Random) -> dict[str, str]:
    subject, other = rng.sample((*PEOPLE, *NAMES), 2)
    classifier, noun = rng.choice(CLASSIFIED)
    return {
        "s": subject,
        "b": other,
        "c": classifier,
        "o": noun,
        "wrong": rng.choice(tuple(cl for cl, words in CLASSIFIER.items() if noun not in words)),
        "place": rng.choice(PLACES),
        "i": rng.choice(INTRANSITIVE),
        "a": rng.choice(ADJECTIVES),
        "t": rng.choice(TIMES),
        "q": rng.choice(("一", "两", "三", "四", "五")),
    }


def freeze_batch(
    number: int, seen: set[str], features: tuple[str, ...], error_counts: dict[str, Counter[str]]
):
    rng = random.Random(220_000 + number)
    pairs = []
    coverage: Counter = Counter()
    expanded: Counter = Counter()
    for family in FAMILIES:
        options = GROUPS[family]
        neighbors = [
            tuple(sorted(set(features) ^ set(change)))
            for change in (*((option,) for option in options), *combinations(options, 2))
        ]
        test = rng.sample(neighbors, min(3, len(neighbors)))
        pool = []
        extensions = LATE_PAIRS[family] if number >= 17 else ()
        for lane, template in enumerate((*PAIRS[family], *extensions)):
            for _ in range(10):
                values = context(rng)
                pair = tuple(pattern.format_map(values) for pattern in template)
                if any(text in seen for text in pair):
                    continue
                current = [structural(features, text) for text in pair]
                disagreements = sum(
                    structural(neighbor, text) != answer
                    for neighbor in test
                    for text, answer in zip(pair, current, strict=True)
                )
                # Same answers on the two sides and disagreement between grammars are both useful.
                score = disagreements + 2 * int(current[0] != current[1]) + rng.random()
                pool.append((score, lane, pair))
        pairs.append((family, sorted(pool, reverse=True)))
    result = []
    while len(result) < 100:
        eligible = [(family, pool) for family, pool in pairs if pool]
        if not eligible:
            raise ValueError("Ran out of new contrastive pairs.")
        family, pool = min(
            eligible,
            key=lambda item: (
                coverage[item[0]] / (1 + min(5, sum(error_counts[item[0]].values())) / 5)
            ),
        )
        pick = 0
        if number >= 17 and expanded[family] < 2:
            pick = next(
                (i for i, (_, lane, _) in enumerate(pool) if lane >= len(PAIRS[family])),
                0,
            )
        _, lane, texts = pool.pop(pick)
        if any(text in seen for text in texts):
            continue
        coverage[family] += 1
        expanded[family] += lane >= len(PAIRS[family])
        pair_id = len(result) // 2 + 1
        for text in texts:
            seen.add(text)
            result.append(
                Item(f"z{rng.getrandbits(48):012x}", text, f"{family}/{lane + 1}/{pair_id}")
            )
    return result
