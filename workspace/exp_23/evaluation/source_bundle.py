import bz2
import lzma

from .archive import compact

CODECS = ("zip", "bz2", "xz")


def bundled_sources(files: dict[str, bytes], codec: str) -> dict[str, bytes]:
    modules = {}
    resources = {}
    for name, content in sorted(files.items()):
        if name.endswith(".py"):
            module = name.removesuffix(".py").replace("/", ".")
            modules[module] = content.decode()
        else:
            resources[name] = content
    payload = compact(modules)
    if codec == "zip":
        decoder = ""
        load = "data"
    elif codec == "bz2":
        payload = bz2.compress(payload)
        decoder = "from bz2 import decompress\n"
        load = "decompress(data)"
    elif codec == "xz":
        payload = lzma.compress(payload, preset=6)
        decoder = "from lzma import decompress\n"
        load = "decompress(data)"
    else:
        raise ValueError(f"Unknown source codec {codec!r}")
    runtime = f"""{decoder}import json
import sys
from importlib.machinery import ModuleSpec
from pathlib import Path

_root = Path(__file__).parent
data = (_root / "sources.bin").read_bytes()
sources = json.loads({load})

class SourceFinder:
    def find_spec(self, fullname, path=None, target=None):
        if not fullname.startswith(__name__ + "."):
            return None
        key = fullname.removeprefix(__name__ + ".")
        if key in sources:
            return ModuleSpec(fullname, self)
        if key + ".__init__" in sources:
            return ModuleSpec(fullname, self, is_package=True)
        return None

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        key = module.__name__.removeprefix(__name__ + ".")
        if module.__spec__.submodule_search_locations is not None:
            key += ".__init__"
        module.__file__ = str(_root.joinpath(*key.split(".")).with_suffix(".py"))
        exec(compile(sources[key], module.__file__, "exec"), module.__dict__)

sys.meta_path.insert(0, SourceFinder())
exec(compile(sources["__init__"], __file__, "exec"))
"""
    return resources | {"__init__.py": runtime.encode(), "sources.bin": payload}
