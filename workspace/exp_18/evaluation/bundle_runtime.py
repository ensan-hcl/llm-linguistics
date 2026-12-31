import bz2
import json
import sys
from importlib.abc import Loader, MetaPathFinder
from importlib.machinery import ModuleSpec
from importlib.util import spec_from_loader
from pathlib import Path
from types import ModuleType


class BundledModules(MetaPathFinder, Loader):
    def __init__(self, sources: dict[str, str], directory: Path) -> None:
        self.sources = sources
        self.directory = directory

    def find_spec(self, fullname: str, path=None, target=None) -> ModuleSpec | None:
        if fullname in self.sources:
            return spec_from_loader(fullname, self)
        return None

    def create_module(self, spec: ModuleSpec) -> ModuleType | None:
        return None

    def exec_module(self, module: ModuleType) -> None:
        filename = str(self.directory / (module.__name__.rpartition(".")[2] + ".py"))
        module.__file__ = filename
        exec(compile(self.sources[module.__name__], filename, "exec"), module.__dict__)


_directory = Path(__file__).parent
_sources, _initializer = json.loads(bz2.decompress((_directory / "sources.bz2").read_bytes()))
sys.meta_path.insert(
    0, BundledModules({f"{__name__}.{name}": code for name, code in _sources.items()}, _directory)
)
exec(compile(_initializer, __file__, "exec"))
