import argparse
import ast
import inspect
import io
import json
import os
import subprocess
import sys
import tarfile
import tomllib
from collections.abc import Callable, Mapping
from pathlib import Path
from tempfile import TemporaryDirectory
from textwrap import dedent

from llm_linguistics.collection import load_responses, pending
from llm_linguistics.data import Run, write_json
from llm_linguistics.evaluation import evaluate
from llm_linguistics.redteam import freeze_challenge, load_proposals, score_challenge
from llm_linguistics.theory import predict

from .grammar import Grammar
from .theory import lexicon
from .theory.baseline import Reference

ROOT = Path(__file__).parent
REPO = ROOT.parents[1]
THEORIES: dict[str, Callable[[], Reference | Grammar]] = {"exp3": Reference, "exp4": Grammar}


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=REPO, text=True).strip()


def run_paths() -> list[Path]:
    workspace = ROOT.parent
    historical = (
        workspace / "exp_2" / "runs" / "terra_200",
        workspace / "exp_2" / "runs" / "terra_transfer_40",
        *sorted((workspace / "exp_3" / "rounds").glob("*/manifest.json")),
    )
    return [
        *(
            path.parent if path.name == "manifest.json" else path
            for path in historical
            if path.exists()
        ),
        *(
            p.parent
            for folder in ("rounds", "external")
            for p in sorted(ROOT.glob(f"{folder}/*/manifest.json"))
        ),
    ]


def predictions_for(
    grammars: Mapping[str, Reference | Grammar],
) -> dict[str, Callable[[str], float]]:
    def prediction(grammar: Reference | Grammar) -> Callable[[str], float]:
        return lambda sentence: float(grammar.accepts(sentence))

    return {name: prediction(grammar) for name, grammar in grammars.items()}


def theories() -> dict[str, Callable[[str], float]]:
    return predictions_for({name: factory() for name, factory in THEORIES.items()})


def prior_predictions(revision: str, sentences: list[str]) -> dict[str, float]:
    paths = ["src", "workspace/exp_4"]
    local = git("ls-tree", "--name-only", revision, "--", "workspace/exp_4/theory/lexicon.py")
    if not local:
        # Replay archived revisions with the code they used at the time.
        paths.extend(
            git(
                "ls-tree", "--name-only", revision, "--", "workspace/exp_2", "workspace/exp_3"
            ).splitlines()
        )
    archive = subprocess.check_output(["git", "archive", revision, *paths], cwd=REPO)
    with TemporaryDirectory(prefix="exp4-prior-", dir="/tmp") as directory:
        with tarfile.open(fileobj=io.BytesIO(archive)) as files:
            files.extractall(directory, filter="data")
        code = """
import json, sys
from workspace.exp_4.grammar import Grammar
grammar = Grammar()
sentences = json.load(sys.stdin)
print(json.dumps({sentence: float(grammar.accepts(sentence)) for sentence in sentences}))
"""
        return json.loads(
            subprocess.run(
                [sys.executable, "-c", code],
                cwd=directory,
                env={**os.environ, "PYTHONPATH": "src:."},
                input=json.dumps(sentences),
                text=True,
                check=True,
                capture_output=True,
            ).stdout
        )


def size_proxies(grammar: Reference | Grammar) -> dict[str, int]:
    # Expanded grammar size is a diagnostic, not a formal minimality measure.
    return {
        "productions": sum(map(len, grammar.rules.values())),
        "nonterminals": len(grammar.rules),
        "lexical_categories": len(grammar.lexicon),
        "distinct_surface_forms": len(set().union(*grammar.lexicon.values())),
    }


def complexity(grammar: Reference | Grammar) -> dict:
    nodes = [
        node
        for name in ("_arguments", "_nominals", "_define_current")
        for node in ast.walk(ast.parse(dedent(inspect.getsource(getattr(grammar, name)))))
    ]
    rule_sites = sum(
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name | ast.Attribute)
        and (node.func.id if isinstance(node.func, ast.Name) else node.func.attr) == "add"
        for node in nodes
    )
    noun_classes = set(lexicon.NOUN_CLASSES) | getattr(grammar, "extra_noun_classes", {}).keys()
    return {
        "source": {
            "rule_sites": rule_sites,
            "conditionals": sum(isinstance(node, ast.If | ast.IfExp) for node in nodes),
            "frames": len(grammar.frames),
            "noun_lemmas": len(lexicon.NOUNS) + len(getattr(grammar, "extra_nouns", {})),
            "verb_lemmas": len(lexicon.verbs()),
            "compound_lemmas": len(lexicon.COMPOUNDS)
            + len(getattr(grammar, "extra_compounds", {})),
            "noun_classes": len(noun_classes),
            "used_noun_classes": len(noun_classes & grammar.lexicon.keys()),
            "special_verb_frame_assignments": sum(map(len, lexicon.SPECIAL_FRAMES.values())),
        },
        "expanded": {**size_proxies(grammar), "argument_signatures": len(grammar._argument_table)},
    }


def stats() -> dict:
    return {name: complexity(factory()) for name, factory in THEORIES.items()}


def prepare(
    round_name: str,
    seed: int,
    batch_size: int,
    backend: str,
    *,
    dictionary_probe: bool,
    unrestricted_dictionary_probe: bool,
    derived_dictionary_probe: bool,
    frame_probe: bool,
    frame_profiles: Path | None,
    npi_probe: bool,
    genitive_probe: bool,
    light_verb_probe: bool,
    content_subject_probe: bool,
    temporal_boundary_probe: bool,
    honorific_probe: bool,
    broad_subject_probe: bool,
    prior_revision: str | None,
    valency_path: Path | None,
) -> None:
    revision = git("rev-parse", "HEAD")
    if git(
        "status",
        "--porcelain",
        "--",
        "src",
        ":(glob)workspace/exp_4/**/*.py",
        ":(glob)workspace/exp_*/rounds/*/manifest.json",
        f"workspace/exp_4/proposals/{round_name}",
    ):
        raise ValueError("Commit the theory, workflow and proposals before freezing predictions.")
    directory = ROOT / "rounds" / round_name
    if directory.exists():
        raise ValueError(f"Round already exists: {directory}")
    grammar = Grammar()
    proposals = load_proposals(sorted((ROOT / "proposals" / round_name).glob("*.json")))
    grammars: dict[str, Reference | Grammar] = {"exp3": Reference(), "exp4": grammar}
    if npi_probe:
        from .probes.npi_probe import FreeNPIOrder

        grammars["free_npi_order"] = FreeNPIOrder()
    if genitive_probe:
        from .probes.genitive_probe import GenitiveRelative

        grammars["genitive_no_object"] = GenitiveRelative(allow_object=False)
        grammars["genitive_object"] = GenitiveRelative(allow_object=True)
    if light_verb_probe:
        from .probes.light_verb_probe import LightVerbSelection

        grammars["light_verb_selection"] = LightVerbSelection()
    if content_subject_probe:
        from .probes.light_verb_probe import ContentSubjectSelection

        grammars["content_subject_selection"] = ContentSubjectSelection()
    if temporal_boundary_probe:
        from .probes.temporal_probe import TemporalBoundary

        grammars["temporal_boundary"] = TemporalBoundary()
    if honorific_probe:
        from .probes.honorific_probe import HonorificProjection

        grammars["honorific_restricted"] = HonorificProjection(restrict_stem=True)
        grammars["honorific_unrestricted"] = HonorificProjection(restrict_stem=False)
    if broad_subject_probe:
        from .probes.broad_subject import (
            BodyPartSubject,
            BodyPartVocabulary,
            GeneralizedIntransitiveSubject,
        )

        grammars["body_part_vocabulary"] = BodyPartVocabulary()
        grammars["body_part_subject"] = BodyPartSubject()
        grammars["body_subject_with_adjuncts"] = BodyPartSubject(intervening_adjuncts="local")
        grammars["body_subject_shared_modifiers"] = BodyPartSubject(intervening_adjuncts="count")
        grammars["generalized_intransitive_subject"] = GeneralizedIntransitiveSubject()
        grammars["body_based_adjectives"] = BodyPartSubject(replace_adjective_double=True)

    def normalize(sentence: str) -> str:
        if temporal_boundary_probe:
            return "、".join(grammar.normalize(part) for part in sentence.split("、"))
        return grammar.normalize(sentence)

    dictionary_info = None
    if dictionary_probe:
        from .datasets.lexical_coverage import DictionaryGrammar, candidates

        augmented, dictionary_info = candidates(
            grammar,
            [sentence for proposal in proposals for sentence in (proposal.good, proposal.bad)],
            valency_path,
            derive_verbs=derived_dictionary_probe,
        )
        grammars.update({name: model for name, model in augmented.items() if name != "closed"})
        if unrestricted_dictionary_probe:
            model = augmented["valency" if valency_path is not None else "morphology"]
            if not isinstance(model, DictionaryGrammar):
                raise TypeError("The unrestricted probe requires an extended dictionary grammar.")
            grammars["unrestricted_dictionary"] = DictionaryGrammar(
                model.entries, semantic_cases=False
            )
    frame_info = None
    if frame_probe or frame_profiles is not None:
        from .search.frame_ablation import PROBES, MergedArguments

        profiles: dict[str, dict] = (
            {
                name: {"aliases": aliases, "extra_quote": quote}
                for name, (aliases, quote) in PROBES.items()
            }
            if frame_probe
            else {}
        )
        if frame_profiles is not None:
            source = frame_profiles.resolve().relative_to(REPO).as_posix()
            for name, config in tomllib.loads(git("show", f"{revision}:{source}")).items():
                if name in profiles:
                    raise ValueError(f"Duplicate frame profile: {name}")
                profiles[name] = config
        if grammars.keys() & profiles.keys():
            raise ValueError("Frame profiles require unique theory names.")
        frame_info = {}
        for name, config in profiles.items():
            candidate: Grammar
            if "semantic_cases" in config:
                candidate = Grammar(semantic_cases=config["semantic_cases"])
            elif "case_projection" in config:
                from .probes.role_policy import OrdinaryMovementCases

                candidate = OrdinaryMovementCases(config["case_projection"])
            elif config.get("benefactive_by_base"):
                from .probes.benefactive_probe import BenefactiveByBase

                candidate = BenefactiveByBase()
            elif config.get("nominal_address"):
                from .probes.frame_merge import AddressedNominalPredicates

                candidate = AddressedNominalPredicates()
            elif config.get("arrival_and_resultative"):
                from .probes.frame_merge import ArrivalAndResultative

                candidate = ArrivalAndResultative()
            elif "ease_sources" in config:
                from .probes.role_policy import DerivedEase

                candidate = DerivedEase(config["ease_sources"])
            elif "directional_nominals" in config:
                from .probes.role_policy import DirectionalNominals

                candidate = DirectionalNominals(config["directional_nominals"])
            elif "npi_topic" in config:
                from .probes.npi_probe import BroadNPITopic

                candidate = BroadNPITopic(config["npi_topic"])
            elif "direct_clause_join" in config:
                from .probes.temporal_probe import SinglePassPunctuation

                candidate = SinglePassPunctuation(allow_direct_clauses=config["direct_clause_join"])
            elif "clause_boundary_roles" in config:
                from .probes.temporal_probe import MarkedClauseJoin

                candidate = MarkedClauseJoin(tuple(config["clause_boundary_roles"]))
            elif {"remove_restrictions", "dative_overrides", "directional_frames"} & config.keys():
                from .probes.role_policy import ReducedRolePolicy

                candidate = ReducedRolePolicy(
                    tuple(config.get("remove_restrictions", ())),
                    dative_overrides={
                        frame: tuple(roles)
                        for frame, roles in config.get("dative_overrides", {}).items()
                    },
                    directional_frames=tuple(config["directional_frames"])
                    if "directional_frames" in config
                    else None,
                )
            elif config.get("unified_directional_goal") or config.get("shared_vehicle_goal"):
                candidate = Grammar()
            elif config.get("single_directional_goal"):
                from .probes.role_policy import SingleDirectionalGoal

                candidate = SingleDirectionalGoal(count_dative=config.get("count_dative", False))
            elif config.get("stative_post_link"):
                from .probes.stative_link import PostLinkStative

                candidate = PostLinkStative()
            else:
                candidate = MergedArguments(config["aliases"], tuple(config.get("extra_quote", ())))
            grammars[name] = candidate
            frame_info[name] = {
                **config,
                "quote_frames": sorted(candidate.quote_frames),
                "frames": len(candidate.frames),
                "argument_signatures": len(candidate._argument_table),
            }
    frozen = predictions_for(grammars)
    if prior_revision is not None:
        previous = prior_predictions(
            prior_revision,
            list(dict.fromkeys(s.strip() for p in proposals for s in (p.good, p.bad))),
        )
        frozen["prior_exp4"] = previous.__getitem__
    run = freeze_challenge(
        directory,
        proposals,
        frozen,
        active="exp4",
        revision=revision,
        coverage=grammar.segmentable,
        normalize=normalize,
        previous=(item.sentence for path in run_paths() for item in Run.load(path).items),
        seed=seed,
        batch_size=batch_size,
        backend=backend,
    )
    metrics = {
        name: complexity(model)
        if name in THEORIES
        else {
            "expanded": {**size_proxies(model), "argument_signatures": len(model._argument_table)}
        }
        for name, model in grammars.items()
    }
    write_json(directory / "complexity.json", metrics)
    if prior_revision is not None:
        write_json(directory / "prior_theory.json", {"revision": prior_revision})
    if dictionary_info is not None:
        dictionary_info["segmentable"] = {
            name: [item.id for item in run.items if model.segmentable(item.sentence)]
            for name, model in grammars.items()
        }
        write_json(directory / "dictionary_probe.json", dictionary_info)
    if frame_info is not None:
        write_json(directory / "frame_probe.json", frame_info)
    print(f"{len(run.items)} items / {len(run.requests)} requests")


def compare(output: Path) -> None:
    models = theories()
    result: dict = {"revision": git("rev-parse", "HEAD"), "complexity": stats(), "runs": {}}
    for directory in run_paths():
        run = Run.load(directory)
        if pending(directory, run):
            continue
        responses = load_responses(directory, run)
        predictions = predict(run.items, models)
        report = evaluate(run, responses, predictions)
        changed = [
            {
                "sentence": item.sentence,
                "exp3": predictions["exp3"][item.id],
                "exp4": predictions["exp4"][item.id],
                "judgments": [r.answers[item.id] for r in responses if item.id in r.answers],
            }
            for item in run.items
            if predictions["exp3"][item.id] != predictions["exp4"][item.id]
        ]
        key = directory.relative_to(REPO).as_posix()
        accuracy = {name: value["accuracy"] for name, value in report["theories"].items()}
        result["runs"][key] = {"items": len(run.items), "accuracy": accuracy, "changes": changed}
        print(key, accuracy, flush=True)
    write_json(output, result)


def main() -> None:
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("stats")
    freeze = commands.add_parser("prepare")
    freeze.add_argument(
        "round", choices=sorted(p.name for p in (ROOT / "proposals").glob("round_*"))
    )
    freeze.add_argument("--seed", type=int, required=True)
    freeze.add_argument("--batch-size", type=int, default=16)
    freeze.add_argument("--backend", choices=("agent", "codex"), default="agent")
    freeze.add_argument("--dictionary-probe", action="store_true")
    freeze.add_argument("--unrestricted-dictionary-probe", action="store_true")
    freeze.add_argument("--derived-dictionary-probe", action="store_true")
    freeze.add_argument("--valency", type=Path)
    freeze.add_argument("--frame-probe", action="store_true")
    freeze.add_argument("--frame-profiles", type=Path)
    freeze.add_argument("--npi-probe", action="store_true")
    freeze.add_argument("--genitive-probe", action="store_true")
    freeze.add_argument("--light-verb-probe", action="store_true")
    freeze.add_argument("--content-subject-probe", action="store_true")
    freeze.add_argument("--temporal-boundary-probe", action="store_true")
    freeze.add_argument("--honorific-probe", action="store_true")
    freeze.add_argument("--broad-subject-probe", action="store_true")
    freeze.add_argument("--prior-revision")
    score = commands.add_parser("score")
    score.add_argument("round", choices=sorted(p.name for p in ROOT.glob("rounds/round_*")))
    comparison = commands.add_parser("compare")
    comparison.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.command == "prepare":
        prepare(
            args.round,
            args.seed,
            args.batch_size,
            args.backend,
            dictionary_probe=args.dictionary_probe
            or args.unrestricted_dictionary_probe
            or args.derived_dictionary_probe
            or args.valency is not None,
            unrestricted_dictionary_probe=args.unrestricted_dictionary_probe,
            derived_dictionary_probe=args.derived_dictionary_probe,
            frame_probe=args.frame_probe,
            frame_profiles=args.frame_profiles,
            npi_probe=args.npi_probe,
            genitive_probe=args.genitive_probe,
            light_verb_probe=args.light_verb_probe,
            content_subject_probe=args.content_subject_probe,
            temporal_boundary_probe=args.temporal_boundary_probe,
            honorific_probe=args.honorific_probe,
            broad_subject_probe=args.broad_subject_probe,
            prior_revision=git("rev-parse", "--verify", f"{args.prior_revision}^{{commit}}")
            if args.prior_revision
            else None,
            valency_path=args.valency,
        )
    elif args.command == "score":
        report = score_challenge(ROOT / "rounds" / args.round)
        print(json.dumps(report["challenge"]["by_source"], indent=2))
    elif args.command == "compare":
        compare(args.output)
    else:
        print(json.dumps(stats(), indent=2))


if __name__ == "__main__":
    main()
