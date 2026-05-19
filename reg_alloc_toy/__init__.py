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
from .liveness import (
    BlockLiveness,
    EdgeLiveness,
    Liveness,
    analyze_liveness,
)

__all__ = [
    "BlockDefUse",
    "Block",
    "BlockLiveness",
    "Branch",
    "CFG",
    "CFGEdge",
    "CondBranch",
    "Definition",
    "DefUse",
    "EdgeLiveness",
    "Function",
    "Instr",
    "IntLiteral",
    "Liveness",
    "Return",
    "Use",
    "Value",
    "VerifyError",
    "analyze_def_use",
    "analyze_liveness",
    "block_def_use",
    "build_cfg",
]
