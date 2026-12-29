from ..grammar import FRAMES, Grammar


class MergedArguments(Grammar):
    def __init__(self, aliases: dict[str, str], extra_quote: tuple[str, ...] = ()) -> None:
        if (aliases.keys() | aliases.values()) - set(FRAMES):
            raise ValueError(f"Unknown frame in {aliases}")
        if aliases.keys() & aliases.values():
            raise ValueError(f"Frame mergers must point directly to retained frames: {aliases}")
        self.aliases = aliases
        self.quote_frames = Grammar.quote_frames.union(extra_quote)
        super().__init__()

    def _arguments(self, frame: str, polarity: str, *, controlled: bool = False) -> str:
        frame = self.aliases.get(frame, frame)
        return super()._arguments(frame, polarity, controlled=controlled)
