from ..grammar import MOTION, VERBAL_SOURCES, Grammar


class BenefactiveByBase(Grammar):
    frames = tuple(frame for frame in Grammar.frames if frame not in {"B", "BI"})

    def _define_current(self) -> None:
        super()._define_current()
        extra_sources = set(VERBAL_SOURCES).difference(MOTION)
        for predicate, alternatives in self.rules.items():
            if not predicate.startswith("VERB_"):
                continue
            _, frame, form = predicate.split("_", 2)
            if frame == "T":
                alternatives[:] = [
                    rhs for rhs in alternatives if not rhs[0].startswith(("VERB_B_", "VERB_BI_"))
                ]
            if frame in extra_sources:
                for suffix in ("WISH", "RECEIVE"):
                    self.add(predicate, f"VERB_{frame}_te_pos", f"@{suffix}_{form}")
                if form.endswith("_neg"):
                    kind = form.removesuffix("_neg")
                    self.add(predicate, f"VERB_{frame}_naide_neg", f"@WISH_{kind}_pos")
