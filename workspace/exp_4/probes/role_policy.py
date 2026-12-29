from ..grammar import MOTION, VERBAL_SOURCES, Grammar

ADJUNCT_DELETIONS = {
    "stative_te_link": ("LINK_TE", {"J"}),
    "arrival_nonverbal_link": ("LINK_NONVERBAL", {"G"}),
    "arrival_location": ("LOC", {"G"}),
    "motion_recipient_goal": ("GOAL_RECIP", set(MOTION)),
    "disembarking_vehicle_goal": ("GOAL_VEHICLE", {"D"}),
}
DATIVE_DELETIONS = {
    "stative_dative": {"J"},
    "reciprocal_dative": {"R"},
    "traversal_dative": {"W"},
    "learning_dative": {"K"},
    "cognitive_dative": {"C"},
    "wish_dative": {"B", "BI"},
    "ease_dative": {"F"},
    "transfer_dative": {"X"},
    "resultative_dative": {"RES"},
}


class ReducedRolePolicy(Grammar):
    def __init__(
        self,
        dropped: tuple[str, ...],
        *,
        dative_overrides: dict[str, tuple[str, ...]] | None = None,
        directional_frames: tuple[str, ...] | None = None,
    ) -> None:
        self.adjunct_exclusions = {
            role: set(frames) for role, frames in Grammar.adjunct_exclusions.items()
        }
        self.dative_adjuncts = dict(Grammar.dative_adjuncts)
        for setting in dropped:
            if setting in ADJUNCT_DELETIONS:
                role, frames = ADJUNCT_DELETIONS[setting]
                if role in self.adjunct_exclusions:
                    self.adjunct_exclusions[role].difference_update(frames)
            else:
                for frame in DATIVE_DELETIONS[setting]:
                    self.dative_adjuncts.pop(frame, None)
        if dative_overrides is not None:
            self.dative_adjuncts.update(dative_overrides)
        if directional_frames is not None:
            self.adjunct_exclusions["GOAL"] = set(self.frames).difference(directional_frames)
        super().__init__()


class DerivedEase(Grammar):
    def __init__(self, policy: str) -> None:
        self.ease_sources = {
            "source": Grammar.ease_sources,
            "potential": {"S": VERBAL_SOURCES},
        }[policy]
        super().__init__()


class DirectionalNominals(Grammar):
    def __init__(self, scope: str) -> None:
        self.targets = {
            "place": ("NP_CORE_PLACE", "NP_CORE_RECIPIENT"),
            "all": ("NP_CORE",),
        }[scope]
        super().__init__()

    def _define_current(self) -> None:
        super()._define_current()
        goals = self.rules["GOAL"]
        self.rules["GOAL"] = [rhs for rhs in goals if rhs[0] != "NP_CORE"] + [
            (target, *rhs[1:]) for rhs in goals if rhs[0] == "NP_CORE" for target in self.targets
        ]


class OrdinaryMovementCases(Grammar):
    def __init__(self, scope: str) -> None:
        self.projections = {
            "path": (("ACC_PATH", "ACC"),),
            "mobile": (("NOM_MOBILE", "NOM"),),
            "movement": (("ACC_PATH", "ACC"), ("NOM_MOBILE", "NOM")),
        }[scope]
        super().__init__()

    def _define_current(self) -> None:
        super()._define_current()
        for specialized, ordinary in self.projections:
            self.rules[specialized] = self.rules[ordinary].copy()


class SingleDirectionalGoal(Grammar):
    def __init__(self, *, count_dative: bool = False, semantic_cases: bool = True) -> None:
        self.goal_roles = {"GOAL"}
        if count_dative:
            self.goal_roles.add("DAT_OTHER")
        super().__init__(semantic_cases=semantic_cases)

    def _define_current(self) -> None:
        super()._define_current()
        if not self.semantic_cases:
            return
        argument_sets = {
            self._arguments(frame, polarity, controlled=controlled)
            for frame in MOTION
            for polarity, controlled in (("pos", False), ("neg", False), ("pos", True))
        }
        for arguments in sorted(argument_sets):
            self._limit_goals(arguments)

    def _limit_goals(self, arguments: str) -> None:
        local = {}
        pending = [arguments]
        while pending:
            name = pending.pop()
            if name in local:
                continue
            local[name] = self.rules[name]
            pending.extend(
                symbol
                for rhs in local[name]
                for symbol in rhs
                if symbol.startswith(arguments + "_") and symbol in self.rules
            )
        for name in local:
            del self.rules[name]
        # Each local projection contributes zero or one goal. Embedded clauses
        # use their own argument sets.
        for name, alternatives in local.items():
            for rhs in alternatives:
                children = [index for index, symbol in enumerate(rhs) if symbol in local]
                projected = [f"{symbol}_GOALS_0" if symbol in local else symbol for symbol in rhs]
                goals = sum(symbol in self.goal_roles for symbol in rhs)
                if goals == 1:
                    self.add(f"{name}_GOALS_1", *projected)
                elif goals == 0:
                    self.add(f"{name}_GOALS_0", *projected)
                    for index in children:
                        one_goal = projected.copy()
                        one_goal[index] = f"{rhs[index]}_GOALS_1"
                        self.add(f"{name}_GOALS_1", *one_goal)
        for count in (0, 1):
            self.add(arguments, f"{arguments}_GOALS_{count}")
