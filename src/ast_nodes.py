from dataclasses import dataclass, field


# Base classes
@dataclass(kw_only=True)
class ASTNode:
    line: int | None = None
    column: int | None = None
    start_offset: int | None = None
    end_offset: int | None = None
    end_line: int | None = None
    end_column: int | None = None


class Stmt(ASTNode):
    pass


@dataclass(kw_only=True)
class Expr(ASTNode):
    # Semantic analysis annotations
    inferred_type: str | None = None
    is_lvalue: bool = False
    resolved_symbol: object | None = None


# Program structure
@dataclass
class Program(ASTNode):
    declarations: list["FunctionDecl"] = field(default_factory=list)


@dataclass
class Parameter(ASTNode):
    type_name: str
    name: str


@dataclass
class FunctionDecl(ASTNode):
    return_type: str
    name: str
    parameters: list[Parameter] = field(default_factory=list)
    body: "Block | None" = None


# Statements
@dataclass
class Block(Stmt):
    statements: list[Stmt] = field(default_factory=list)


@dataclass
class VarDecl(Stmt):
    type_name: str
    name: str
    initializer: Expr | None = None


@dataclass
class ExprStmt(Stmt):
    expression: Expr | None = None


@dataclass
class IfStmt(Stmt):
    condition: Expr
    then_branch: Stmt
    else_branch: Stmt | None = None


@dataclass
class WhileStmt(Stmt):
    condition: Expr
    body: Stmt


@dataclass
class ForStmt(Stmt):
    initializer: Stmt | None
    condition: Expr | None
    update: Expr | None
    body: Stmt


@dataclass
class BreakStmt(Stmt):
    pass


@dataclass
class ContinueStmt(Stmt):
    pass


@dataclass
class ReturnStmt(Stmt):
    expression: Expr | None = None


# Expressions
@dataclass
class IntegerLiteral(Expr):
    value: int


@dataclass
class Variable(Expr):
    name: str


@dataclass
class BinaryExpr(Expr):
    operator: str
    left: Expr
    right: Expr


@dataclass
class UnaryExpr(Expr):
    operator: str
    operand: Expr


@dataclass
class AssignmentExpr(Expr):
    target: Expr
    value: Expr


@dataclass
class CallExpr(Expr):
    function_name: str
    arguments: list[Expr] = field(default_factory=list)
