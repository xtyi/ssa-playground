"""Liveness analysis for the toy SSA-like IR."""

from __future__ import annotations

from dataclasses import dataclass

from .cfg import CFGEdge, build_cfg
from .def_use import analyze_def_use
from .ir import Block, Function, Operand, Value


@dataclass(frozen=True)
class BlockLiveness:
    """Liveness summary at a basic block boundary."""

    block: str
    live_in: tuple[Value, ...]
    live_out: tuple[Value, ...]


@dataclass(frozen=True)
class EdgeLiveness:
    """Values that must be available when one CFG edge is taken."""

    pred: str
    succ: str
    index: int # 确认是哪条边
    live_out: tuple[Value, ...]


@dataclass(frozen=True)
class Liveness:
    """Whole-function liveness analysis result."""

    blocks: dict[str, BlockLiveness]
    edges: dict[tuple[str, str, int], EdgeLiveness]

    def block(self, name: str | Block) -> BlockLiveness:
        if isinstance(name, Block):
            name = name.name
        return self.blocks[name]

    def edge(self, pred: str, succ: str, index: int = 0) -> EdgeLiveness:
        return self.edges[(pred, succ, index)]


def analyze_liveness(func: Function) -> Liveness:
    """Compute live-in/live-out sets for all reachable blocks in a function."""

    cfg = build_cfg(func)
    def_use = analyze_def_use(func)

    live_in: dict[str, tuple[Value, ...]] = {
        block: () for block in cfg.blocks
    }
    live_out: dict[str, tuple[Value, ...]] = {
        block: () for block in cfg.blocks
    }

    changed = True
    while changed:
        changed = False

        for block in cfg.postorder:
            summary = def_use.blocks[block]

            new_live_out = _block_live_out(cfg.successor_edges_of(block), live_in)

            # 进入当前 block 时就存活的, 包括
            # 1. 当前 block 使用外部的
            # 2. 退出当前 block 存活的 - 当前 block 定义的
            new_live_in = _union(
                summary.uses,
                _difference(new_live_out, summary.defs),
            )

            if new_live_in != live_in[block] or new_live_out != live_out[block]:
                live_in[block] = new_live_in
                live_out[block] = new_live_out
                changed = True

    reachable = set(cfg.reachable)
    block_results = {
        block: BlockLiveness(
            block=block,
            live_in=live_in[block] if block in reachable else (),
            live_out=live_out[block] if block in reachable else (),
        )
        for block in cfg.blocks
    }

    edge_results = {
        _edge_key(edge): EdgeLiveness(
            pred=edge.pred,
            succ=edge.succ,
            index=edge.index,
            live_out=(
                _edge_live_out(edge, live_in)
                if edge.pred in reachable
                else ()
            ),
        )
        for edge in cfg.edges
    }

    return Liveness(blocks=block_results, edges=edge_results)


def _block_live_out(
    edges: tuple[CFGEdge, ...],
    live_in: dict[str, tuple[Value, ...]],
) -> tuple[Value, ...]:
    # live_out[B] = union(edge_live_out[B -> S])
    result: tuple[Value, ...] = ()
    for edge in edges:
        result = _union(result, _edge_live_out(edge, live_in))
    return result


def _edge_live_out(
    edge: CFGEdge,
    live_in: dict[str, tuple[Value, ...]],
) -> tuple[Value, ...]:
    # edge_live_out[P -> S] = edge_args[P -> S] union live_in[S]
    return _union(_values(edge.args), live_in.get(edge.succ, ()))


def _values(operands: tuple[Operand, ...]) -> tuple[Value, ...]:
    # values(operands) = {operand | operand is an SSA value}
    return tuple(operand for operand in operands if isinstance(operand, Value))


def _union(
    left: tuple[Value, ...],
    right: tuple[Value, ...],
) -> tuple[Value, ...]:
    # left union right, preserving first-seen order.
    result = list(left)
    seen = {value.name for value in result}
    for value in right:
        if value.name not in seen:
            result.append(value)
            seen.add(value.name)
    return tuple(result)


def _difference(
    left: tuple[Value, ...],
    right: tuple[Value, ...],
) -> tuple[Value, ...]:
    # left - right = {value in left | value not in right}
    remove = {value.name for value in right}
    return tuple(value for value in left if value.name not in remove)


def _edge_key(edge: CFGEdge) -> tuple[str, str, int]:
    # key(edge) = (predecessor, successor, successor-slot index)
    return (edge.pred, edge.succ, edge.index)
