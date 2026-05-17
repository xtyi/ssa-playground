"""A small toy compiler backend playground."""

from .cfg import CFG, CFGEdge, build_cfg
from .def_use import (
    BlockDefUse,
    Definition,
    DefUse,
    Use,
    analyze_def_use,
    block_def_use,
)
from .ir import (
    Block,
    Branch,
    CondBranch,
    Function,
    Instr,
    IntLiteral,
    Return,
    Value,
    VerifyError,
)

__all__ = [
    "BlockDefUse",
    "Block",
    "Branch",
    "CFG",
    "CFGEdge",
    "CondBranch",
    "Definition",
    "DefUse",
    "Function",
    "Instr",
    "IntLiteral",
    "Return",
    "Use",
    "Value",
    "VerifyError",
    "analyze_def_use",
    "block_def_use",
    "build_cfg",
]
