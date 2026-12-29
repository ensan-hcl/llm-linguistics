from ..grammar import MOTION, Grammar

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
    def __init__(self, dropped: tuple[str, ...]) -> None:
        self.adjunct_exclusions = {
            role: set(frames) for role, frames in Grammar.adjunct_exclusions.items()
        }
        self.dative_adjuncts = dict(Grammar.dative_adjuncts)
        for setting in dropped:
            if setting in ADJUNCT_DELETIONS:
                role, frames = ADJUNCT_DELETIONS[setting]
                self.adjunct_exclusions[role].difference_update(frames)
            else:
                for frame in DATIVE_DELETIONS[setting]:
                    self.dative_adjuncts.pop(frame)
        super().__init__()


class UnifiedDirectionalGoal(Grammar):
    adjunct_exclusions = {
        role: frames for role, frames in Grammar.adjunct_exclusions.items() if role != "GOAL_RECIP"
    }

    def _define_current(self) -> None:
        super()._define_current()
        self.rules["GOAL"].extend(self.rules["GOAL_RECIP"])
        if self.semantic_cases:
            del self.rules["GOAL_RECIP"]
