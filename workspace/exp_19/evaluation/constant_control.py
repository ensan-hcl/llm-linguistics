from pathlib import Path
from tempfile import TemporaryDirectory

from llm_linguistics.mdl import pack_theory, predict

from ..experiment.observations import through_exp16
from .archive import MODEL, encode_repairs
from .scoring import consensus_errors, training_cost

DECODER = """from pathlib import Path

from .repair_codec import read_groups


class Grammar:
    def __init__(self, answer):
        self.answer = answer == "1"
        (keys,), _ = read_groups(Path(__file__).with_name("flips.bin"))
        self.repairs = frozenset(keys)

    def accepts(self, text):
        return self.answer ^ (text in self.repairs)
"""


def compare_constants() -> dict:
    history = through_exp16()
    counts = history.counts
    result = {}
    for answer in (False, True):
        keys = consensus_errors(counts, [answer] * len(counts))
        with TemporaryDirectory(prefix="exp19-constant-") as path:
            root = Path(path)
            module = root / "constant_model"
            module.mkdir()
            (module / "__init__.py").write_text(DECODER)
            (module / "repair_codec.py").write_bytes((MODEL / "repair_codec.py").read_bytes())
            (module / "flips.bin").write_bytes(encode_repairs(keys))
            archive = pack_theory(
                root,
                [file.relative_to(root).as_posix() for file in module.iterdir()],
                {"text": ("constant_model", "Grammar", str(int(answer)))},
            )
        computed = [answer ^ (text in keys) for text in counts]
        if predict(archive, [("text", text) for text in counts]) != computed:
            raise ValueError("The constant archive changed its exact corrections.")
        result[str(int(answer))] = {
            "zip_mdl_bytes": training_cost(len(archive), counts, computed),
            "exact_repairs": len(keys),
        }
    return result
