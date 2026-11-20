from dataclasses import dataclass, field


@dataclass
class SymbolInfo:
    name: str
    kind: str
    type_name: str
    parameters: list[str] = field(default_factory=list)
    defined: bool = False
    line: int | None = None
    column: int | None = None
    declarations: list[object] = field(default_factory=list)

    # Symbol table metadata
    scope_id: str | None = None
    scope_kind: str | None = None
    references: list[dict] = field(default_factory=list)


class Scope:

    def __init__(
        self,
        parent=None,
        scope_id="S0",
        kind="global",
        owner=None,
        line=None,
        column=None,
    ):
        self.parent = parent
        self.scope_id = scope_id
        self.kind = kind
        self.owner = owner
        self.line = line
        self.column = column

        self.symbols: dict[str, SymbolInfo] = {}
        self.children: list["Scope"] = []

        if parent is not None:
            parent.children.append(self)

    def define(self, symbol: SymbolInfo) -> bool:

        if symbol.name in self.symbols:
            return False

        symbol.scope_id = self.scope_id
        symbol.scope_kind = self.kind

        self.symbols[symbol.name] = symbol
        return True

    def lookup_local(self, name: str):
        return self.symbols.get(name)

    def lookup(self, name: str):

        current = self

        while current is not None:

            symbol = current.lookup_local(name)

            if symbol is not None:
                return symbol

            current = current.parent

        return None


class SymbolTable:

    def __init__(self):

        self.global_scope = Scope(
            scope_id="S0",
            kind="global",
        )

        self.current_scope = self.global_scope
        self.scopes = [self.global_scope]
        self.next_scope_id = 1

    def enter_scope(
        self,
        kind="block",
        owner=None,
        node=None,
    ):

        scope_id = f"S{self.next_scope_id}"
        self.next_scope_id += 1

        scope = Scope(
            parent=self.current_scope,
            scope_id=scope_id,
            kind=kind,
            owner=owner,
            line=getattr(node, "line", None),
            column=getattr(node, "column", None),
        )

        self.scopes.append(scope)
        self.current_scope = scope

        return scope

    def exit_scope(self):

        if self.current_scope.parent is None:
            raise RuntimeError("Cannot exit global scope")

        self.current_scope = self.current_scope.parent

    def define(self, symbol: SymbolInfo) -> bool:
        return self.current_scope.define(symbol)

    def lookup(self, name: str):
        return self.current_scope.lookup(name)

    def lookup_global(self, name: str):
        return self.global_scope.lookup_local(name)

    def record_reference(self, symbol, node, usage):

        symbol.references.append({
            "usage": usage,
            "line": getattr(node, "line", None),
            "column": getattr(node, "column", None),
        })

    @staticmethod
    def format_location(line, column):

        if line is None or column is None:
            return "unknown"

        return f"{line}:{column}"

    def dump(self):

        lines = []
        lines.append("========== SYMBOL TABLE ==========")

        for scope in self.scopes:

            parent_id = (
                scope.parent.scope_id
                if scope.parent is not None
                else "None"
            )

            lines.append("")
            lines.append(
                f"Scope {scope.scope_id} "
                f"[kind={scope.kind}, owner={scope.owner}, "
                f"parent={parent_id}]"
            )

            if not scope.symbols:
                lines.append("  (no symbols)")
                continue

            for symbol in scope.symbols.values():

                location = self.format_location(
                    symbol.line,
                    symbol.column,
                )

                if symbol.kind == "function":
                    signature = (
                        f"{symbol.type_name} "
                        f"{symbol.name}("
                        f"{', '.join(symbol.parameters)})"
                    )
                else:
                    signature = (
                        f"{symbol.type_name} {symbol.name}"
                    )

                lines.append(
                    f"  {symbol.kind}: {signature}"
                )

                lines.append(
                    f"    scope: {symbol.scope_id}"
                )

                lines.append(
                    f"    declaration: {location}"
                )

                if symbol.kind == "function":
                    lines.append(
                        f"    defined: {symbol.defined}"
                    )

                for reference in symbol.references:

                    ref_location = self.format_location(
                        reference["line"],
                        reference["column"],
                    )

                    lines.append(
                        f"    reference ({reference['usage']}): "
                        f"{ref_location}"
                    )

        lines.append("")
        lines.append("==================================")

        return "\n".join(lines)
