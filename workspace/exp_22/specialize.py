import ast
from functools import lru_cache


class Specialize(ast.NodeTransformer):
    """Compile the chosen rules into the shipped program."""

    def __init__(self, enabled: frozenset[str]) -> None:
        self.enabled = enabled

    def visit_Compare(self, node: ast.Compare) -> ast.AST:
        if (
            isinstance(node.left, ast.Constant)
            and isinstance(node.left.value, str)
            and len(node.ops) == 1
            and isinstance(node.ops[0], ast.In)
            and isinstance(node.comparators[0], ast.Name)
            and node.comparators[0].id in {"features", "flags"}
        ):
            return ast.Constant(node.left.value in self.enabled)
        return self.generic_visit(node)

    def visit_BoolOp(self, node: ast.BoolOp) -> ast.AST:
        self.generic_visit(node)
        if isinstance(node.op, ast.And) and isinstance(node.values[0], ast.Constant):
            if not node.values[0].value:
                return ast.Constant(False)
            if len(node.values) == 2:
                return node.values[1]
            return ast.BoolOp(ast.And(), node.values[1:])
        return node

    def visit_If(self, node: ast.If) -> ast.If | list[ast.stmt]:
        self.generic_visit(node)
        if isinstance(node.test, ast.Constant):
            return node.body if node.test.value else node.orelse
        return node


@lru_cache(maxsize=512)
def specialize(source: str, features: tuple[str, ...]) -> str:
    module = ast.parse(source)
    module = Specialize(frozenset(features)).visit(module)
    module.body = [
        node
        for node in module.body
        if not (
            isinstance(node, ast.Assign)
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id in {"GROUPS", "flags"}
        )
    ]
    for node in module.body:
        if isinstance(node, ast.FunctionDef) and node.name == "chart":
            node.body = [
                step
                for step in node.body
                if not (
                    isinstance(step, ast.Assign)
                    and isinstance(step.targets[0], ast.Name)
                    and step.targets[0].id == "flags"
                )
            ]
    return ast.unparse(module) + "\n"
