from llm_linguistics.mdl import predict
from workspace.exp_23.evaluation.archive import ROOT, package
from workspace.exp_23.evaluation.compare import frozen_structural_sources
from workspace.exp_23.evaluation.incremental import ENTRY, snapshot
from workspace.exp_23.evaluation.repair_encoding import dictionary_repairs
from workspace.exp_23.evaluation.source_bundle import bundled_sources
from workspace.exp_23.model.realization import realize


def test_slots_preserve_order_and_allow_unpronounced_material() -> None:
    assert realize("@VT", ("", "@RES"), "ASP") == ("@VT ASP", "@VT @RES ASP")
    assert realize("高", ("い", "かった"), joiner="") == ("高い", "高かった")
    assert realize("看", "不", "看", joiner="") == ("看不看",)


def test_shared_realization_keeps_prerepair_decisions_in_three_languages() -> None:
    examples = [
        ("en", "She was trying to find the dog."),
        ("en", "The editor read any report."),
        ("ja", "このビルはとても高い。"),
        ("ja", "庭に花が二つ咲いた。"),
        ("zh", "老师把报告看完了。"),
        ("zh", "他看不看那本书吗？"),
    ]
    original = package(frozen_structural_sources("preserved"), *ENTRY)
    current, _ = snapshot()
    assert predict(original, examples) == predict(current, examples)


def test_bundled_sources_can_use_shared_dictionary_corrections() -> None:
    examples = [("en", "She left."), ("ja", "このビルは高い。"), ("zh", "老师把报告看完了。")]
    before = frozen_structural_sources("preserved")
    original = predict(package(before, *ENTRY), examples)
    payload, _ = dictionary_repairs({examples[0], examples[2]})
    files = before | {"repairs.py": (ROOT / "model" / "repairs.py").read_bytes()}
    archive = package(bundled_sources(files, "bz2") | {"repairs.bin": payload}, *ENTRY)
    assert predict(archive, examples) == [not original[0], original[1], not original[2]]
