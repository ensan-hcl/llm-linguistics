from workspace.exp_19.experiment.learn import boundary, contrast_edges
from workspace.exp_19.model.field import alternatives, pressure
from workspace.exp_19.model.signals import local_signals, surface_units


def test_feedback_compares_substitutions_at_the_same_position() -> None:
    weights = {"en0:these owls": 4, "en0:this owls": -2, "en2:these s": 3, "en2:this s": -1}
    repairs = alternatives(surface_units("This owls fly.", "en"), "en", weights)
    best = max(repairs, key=lambda repair: repair.gain(agreement=False))
    assert (best.position, best.replacement, best.surface_gain, best.schematic_gain) == (
        0,
        "these",
        6,
        4,
    )
    assert pressure(repairs, toll=2, agreement=False) == 8
    assert pressure(repairs, toll=2, agreement=True) == 6


def test_utterance_keys_are_not_local_signals() -> None:
    features = set(local_signals(("the", "books"), "en"))
    assert "en0:the books" not in features
    assert not any(
        window.endswith("$") and window.split(":", 1)[1].startswith("^") for window in features
    )


def test_contrasts_compare_opposite_judgments_only() -> None:
    variants = [
        ("the", "birds", "are", "singing"),
        ("the", "birds", "is", "singing"),
        ("the", "birds", "are", "calling"),
    ]
    assert contrast_edges(variants, [True, False, True]) == [(0, 1)]


def test_calibration_keeps_tied_scores_together() -> None:
    assert boundary([-4, 0, 0, 4], [False, False, True, True], 0) == (0, 1)
