import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
from pathlib import Path

from . import codex
from .collection import (
    DEFAULT_MODEL,
    PROMPT_VARIANTS,
    load_responses,
    pending,
    prepare,
    record,
)
from .data import Request, Run, load_items, read_json
from .evaluation import evaluate


def parser() -> argparse.ArgumentParser:
    cli = argparse.ArgumentParser(prog="llm-linguistics")
    commands = cli.add_subparsers(dest="command", required=True)

    setup = commands.add_parser("prepare", help="Freeze items, prompts and sampling plan.")
    setup.add_argument("items", type=Path)
    setup.add_argument("run", type=Path)
    setup.add_argument("--model", default=DEFAULT_MODEL)
    setup.add_argument("--backend", choices=["agent", "codex"], default="agent")
    setup.add_argument("--effort", default="low")
    setup.add_argument("--language", default="en")
    setup.add_argument("--variety", default="standard contemporary English")
    setup.add_argument("--variant", choices=PROMPT_VARIANTS, default="direct")
    setup.add_argument("--seed", type=int, default=0)
    setup.add_argument("--repeats", type=int, default=1)
    setup.add_argument("--batch-size", type=int, default=1)

    show = commands.add_parser("pending", help="Print outstanding requests as JSONL.")
    show.add_argument("run", type=Path)

    ingest = commands.add_parser("record", help="Import one independently obtained agent response.")
    ingest.add_argument("run", type=Path)
    ingest.add_argument("request_id")
    ingest.add_argument("response", help="Path to raw JSON, or - to read stdin.")
    ingest.add_argument("--source-id", required=True)

    collect = commands.add_parser("collect", help="Run outstanding queries via Codex CLI.")
    collect.add_argument("run", type=Path)
    collect.add_argument("--executable")
    collect.add_argument("--limit", type=int)
    collect.add_argument("--workers", type=int, default=1)
    collect.add_argument("--timeout", type=float, default=120)

    score = commands.add_parser("evaluate", help="Score executable-theory predictions.")
    score.add_argument("run", type=Path)
    score.add_argument("predictions", type=Path)
    score.add_argument("--description-bits", type=Path)
    score.add_argument("--allow-partial", action="store_true")
    return cli


def main() -> None:
    cli = parser()
    args = cli.parse_args()
    try:
        if args.command == "prepare":
            run = prepare(
                load_items(args.items),
                model=args.model,
                effort=args.effort,
                backend=args.backend,
                language=args.language,
                variety=args.variety,
                variant=args.variant,
                seed=args.seed,
                repeats=args.repeats,
                batch_size=args.batch_size,
            )
            run.save(args.run)
            print(f"Prepared {len(run.requests)} requests in {args.run}")
            return
        run = Run.load(args.run)
        if args.command == "pending":
            for request in pending(args.run, run):
                print(json.dumps(asdict(request), ensure_ascii=False))
        elif args.command == "record":
            raw = sys.stdin.read() if args.response == "-" else Path(args.response).read_text()
            record(
                args.run,
                run,
                args.request_id,
                raw,
                source_id=args.source_id,
                audit="operator_attested",
            )
        elif args.command == "collect":
            if run.backend != "codex":
                raise ValueError("Prepare a separate run with --backend codex.")
            if args.limit is not None and args.limit < 1:
                raise ValueError("--limit must be positive.")
            if args.workers < 1 or args.timeout <= 0:
                raise ValueError("--workers and --timeout must be positive.")
            requests = pending(args.run, run)[: args.limit]

            def observe(request: Request) -> None:
                source_id, raw = codex.query(
                    request,
                    run,
                    executable=args.executable,
                    timeout=args.timeout,
                )
                record(
                    args.run,
                    run,
                    request.id,
                    raw,
                    source_id=source_id,
                    audit="codex_events",
                )
                print(f"Recorded {request.id}", file=sys.stderr)

            with ThreadPoolExecutor(max_workers=args.workers) as executor:
                for start in range(0, len(requests), args.workers):
                    # Finish the in-flight group, but don't launch new work after a failure.
                    list(executor.map(observe, requests[start : start + args.workers]))
        elif args.command == "evaluate":
            report = evaluate(
                run,
                load_responses(args.run, run),
                read_json(args.predictions),
                allow_partial=args.allow_partial,
                description_bits=read_json(args.description_bits)
                if args.description_bits
                else None,
            )
            print(json.dumps(report, ensure_ascii=False, indent=2))
    except (ValueError, OSError, RuntimeError, subprocess.TimeoutExpired) as error:
        cli.exit(1, f"error: {error}\n")


if __name__ == "__main__":
    main()
