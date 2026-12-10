#!/usr/bin/env python3
"""Print the tool -> action table of MCP-CAPABILITIES.md from a davinci-resolve-mcp checkout.

    python3 list_actions.py /opt/davinci-resolve-mcp/src/server.py

Reads the source without importing it, so it needs neither Resolve nor the
server's venv. The names are the ones each tool offers back when it is called
with an unknown action: the list passed to `_unknown()`, or the `ActionTable`
a tool is built on. An action a tool handles but does not offer is not counted.
"""

import ast
import sys


def main(path):
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    functions, constants = {}, {}
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions[node.name] = node
        elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            constants[node.targets[0].id] = node.value

    def names(expr):
        if isinstance(expr, ast.Constant):
            return [expr.value]
        if isinstance(expr, (ast.List, ast.Tuple)):
            return [n for item in expr.elts for n in names(item)]
        if isinstance(expr, ast.Starred):
            return names(expr.value)
        if isinstance(expr, ast.BinOp):
            return names(expr.left) + names(expr.right)
        if isinstance(expr, ast.Name):
            return names(constants[expr.id])
        if isinstance(expr, ast.Call):
            func = ast.unparse(expr.func)
            if func == "ActionTable":
                return [names(action.args[0])[0] for action in expr.args[1].elts]
            if func in ("list", "sorted", "tuple") and len(expr.args) == 1:
                return names(expr.args[0])
        raise SystemExit(f"cannot read an action list: {ast.unparse(expr)[:120]}")

    def actions_of(function):
        calls = [c for c in ast.walk(function) if isinstance(c, ast.Call)]
        for call in calls:
            if ast.unparse(call.func) == "_unknown":
                return names(call.args[1])
        # A tool with no _unknown of its own hands over to a table or a helper.
        for node in ast.walk(function):
            if isinstance(node, ast.Name):
                value = constants.get(node.id)
                if isinstance(value, ast.Call) and ast.unparse(value.func) == "ActionTable":
                    return names(value)
        helper = functions.get(f"_{function.name}_sync")
        if helper:
            return actions_of(helper)
        raise SystemExit(f"no action list found for {function.name}")

    rows = [
        (node.name, list(dict.fromkeys(actions_of(node))))
        for node in functions.values()
        if any("mcp.tool" in ast.unparse(d) for d in node.decorator_list)
    ]
    print("| Tool | Actions | Names |\n|---|---|---|")
    for tool, found in rows:
        print(f"| `{tool}` | {len(found)} | {', '.join(f'`{n}`' for n in found)} |")
    print(f"\n{len(rows)} tools, {sum(len(f) for _, f in rows)} actions", file=sys.stderr)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
