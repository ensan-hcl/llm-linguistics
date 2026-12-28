import json
import random
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

from .data import Item, Request, Run, parse_json, read_json, write_json

DEFAULT_MODEL = "gpt-6.1-terra"
PROMPT_VARIANTS = {
    "direct": "Is each sentence grammatical in {variety}?",
    "acceptability": "Would each sentence be acceptable on grammatical grounds in {variety}?",
}


def make_prompt(
    items: list[Item], variety: str, variant: str = "direct", language: str = "en"
) -> str:
    question = PROMPT_VARIANTS[variant].format(variety=variety)
    payload = {item.id: item.sentence for item in items}
    if language == "ja":
        question = {
            "direct": f"以下の各文は、{variety}として文法的に成立しますか？",
            "acceptability": f"以下の各文は、{variety}として文法面で容認できますか？",
        }[variant]
        return (
            f"{question}\n"
            "自身の言語的直観のみに基づいて判断してください。ツール、プログラム、コード、"
            "インターネット、ファイル、他のエージェント、その他の外部情報源を一切使用しないでください。"
            "意味のもっともらしさ、事実性、頻度、文体の好みではなく文法性を判断してください。"
            "各文は独立に、与えられたままの文として判断し、修正しないでください。"
            "各IDに対し文法的ならtrue、非文法的ならfalseを対応させたJSONオブジェクトのみを返してください。"
            "判断理由は不要です。\n\n" + json.dumps(payload, ensure_ascii=False)
        )
    return (
        f"{question}\n"
        "Use only your own linguistic intuition. Do not use any tools, programs, code, "
        "internet resources, files, other agents, or external references. "
        "Judge grammaticality, not plausibility, truth, frequency, register preference, "
        "or style. Treat each sentence independently and literally; do not repair it. "
        "Return exactly one JSON object mapping each supplied ID to true (grammatical) "
        "or false (ungrammatical). Do not explain your judgments.\n\n"
        + json.dumps(payload, ensure_ascii=False)
    )


def prepare(
    items: list[Item],
    *,
    model: str = DEFAULT_MODEL,
    effort: str = "low",
    backend: str = "agent",
    language: str = "en",
    variety: str = "standard contemporary English",
    variant: str = "direct",
    seed: int = 0,
    repeats: int = 1,
    batch_size: int = 1,
    separate_groups: Mapping[str, str] | None = None,
) -> Run:
    ids = [item.id for item in items]
    if (
        not items
        or len(set(ids)) != len(ids)
        or any(not item.id or not item.sentence for item in items)
    ):
        raise ValueError("Items must have unique, nonempty IDs and nonempty sentences.")
    if repeats < 1 or batch_size < 1:
        raise ValueError("repeats and batch_size must be positive.")
    if backend not in {"agent", "codex"}:
        raise ValueError(f"Unknown backend: {backend}")
    rng = random.Random(seed)
    requests: list[Request] = []
    for trial in range(repeats):
        shuffled = items.copy()
        rng.shuffle(shuffled)
        if separate_groups is None:
            batches = [shuffled[i : i + batch_size] for i in range(0, len(shuffled), batch_size)]
        else:
            if set(separate_groups) != set(ids):
                raise ValueError("Separation groups must cover the item set.")
            n_batches = (len(items) + batch_size - 1) // batch_size
            groups: dict[str, list[Item]] = {}
            for item in shuffled:
                groups.setdefault(separate_groups[item.id], []).append(item)
            batches = [[] for _ in range(n_batches)]
            cursor = 0
            for group in groups.values():
                if len(group) > n_batches:
                    raise ValueError("Not enough batches to separate group members.")
                for item in group:
                    batches[cursor % n_batches].append(item)
                    cursor += 1
            for batch in batches:
                rng.shuffle(batch)
            rng.shuffle(batches)
        for batch in batches:
            requests.append(
                Request(
                    id=f"r{len(requests) + 1:06}",
                    trial=trial,
                    item_ids=[item.id for item in batch],
                    prompt=make_prompt(batch, variety, variant, language),
                )
            )
    return Run(
        model=model,
        effort=effort,
        backend=backend,
        language=language,
        variety=variety,
        prompt_variant=variant,
        seed=seed,
        repeats=repeats,
        batch_size=batch_size,
        items=items,
        requests=requests,
    )


@dataclass(frozen=True)
class Response:
    request_id: str
    source_id: str
    audit: str
    raw: str
    answers: dict[str, bool]
    recorded_at: str


def parse_answers(request: Request, raw: str) -> dict[str, bool]:
    answers = parse_json(raw)
    if not isinstance(answers, dict) or set(answers) != set(request.item_ids):
        raise ValueError(f"{request.id}: response IDs do not match the request.")
    if any(type(value) is not bool for value in answers.values()):
        raise ValueError(f"{request.id}: judgments must be JSON booleans.")
    return answers


def response_path(directory: Path, request: Request) -> Path:
    return directory / "responses" / f"{request.id}.json"


def pending(directory: Path, run: Run) -> list[Request]:
    return [request for request in run.requests if not response_path(directory, request).exists()]


def record(
    directory: Path,
    run: Run,
    request_id: str,
    raw: str,
    *,
    source_id: str,
    audit: str,
) -> Response:
    request = next((request for request in run.requests if request.id == request_id), None)
    if request is None:
        raise ValueError(f"Unknown request ID: {request_id}")
    if not source_id.strip() or audit not in {"operator_attested", "codex_events"}:
        raise ValueError("A source ID and a supported audit method are required.")
    if (run.backend == "codex") != (audit == "codex_events"):
        raise ValueError("Response audit does not match the run backend.")
    response = Response(
        request_id=request.id,
        source_id=source_id,
        audit=audit,
        raw=raw,
        answers=parse_answers(request, raw),
        recorded_at=datetime.now(UTC).isoformat(),
    )
    write_json(response_path(directory, request), asdict(response))
    return response


def load_responses(directory: Path, run: Run) -> list[Response]:
    responses: list[Response] = []
    for request in run.requests:
        path = response_path(directory, request)
        if not path.exists():
            continue
        response = Response(**read_json(path))
        if response.request_id != request.id or response.answers != parse_answers(
            request, response.raw
        ):
            raise ValueError(f"Inconsistent saved response: {path}")
        responses.append(response)
    return responses
