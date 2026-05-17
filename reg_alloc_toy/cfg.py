"""Control-flow graph helpers for the toy IR."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TypeVar

from .ir import Block, Function, Operand

K = TypeVar("K")
V = TypeVar("V")


@dataclass(frozen=True)
class CFGEdge:
    """One concrete control-flow edge from a terminator successor slot."""

    pred: str
    succ: str
    args: tuple[Operand, ...]
    index: int


@dataclass(frozen=True)
class CFG:
    """Predecessor/successor indexes for a function."""

    blocks: tuple[str, ...]
    entry: str | None
    edges: tuple[CFGEdge, ...]
    successors: dict[str, tuple[str, ...]]
    predecessors: dict[str, tuple[str, ...]]
    successor_edges: dict[str, tuple[CFGEdge, ...]]
    predecessor_edges: dict[str, tuple[CFGEdge, ...]]

    def successors_of(self, block: str | Block) -> tuple[str, ...]:
        return self.successors.get(_block_name(block), ())

    def predecessors_of(self, block: str | Block) -> tuple[str, ...]:
        return self.predecessors.get(_block_name(block), ())

    def successor_edges_of(self, block: str | Block) -> tuple[CFGEdge, ...]:
        return self.successor_edges.get(_block_name(block), ())

    def predecessor_edges_of(self, block: str | Block) -> tuple[CFGEdge, ...]:
        return self.predecessor_edges.get(_block_name(block), ())


def build_cfg(func: Function) -> CFG:
    blocks = tuple(block.name for block in func.blocks)
    successor_edges: dict[str, list[CFGEdge]] = {name: [] for name in blocks}
    predecessor_edges: dict[str, list[CFGEdge]] = {name: [] for name in blocks}
    successors: dict[str, list[str]] = {name: [] for name in blocks}
    predecessors: dict[str, list[str]] = {name: [] for name in blocks}
    edges: list[CFGEdge] = []

    for block in func.blocks:
        for index, target in enumerate(block.successors()):
            edge = CFGEdge(
                pred=block.name,
                succ=target.name,
                args=target.args,
                index=index,
            )
            edges.append(edge)
            successor_edges.setdefault(block.name, []).append(edge)
            predecessor_edges.setdefault(target.name, []).append(edge)
            _append_unique(successors.setdefault(block.name, []), target.name)
            _append_unique(predecessors.setdefault(target.name, []), block.name)

    return CFG(
        blocks=blocks,
        entry=blocks[0] if blocks else None,
        edges=tuple(edges),
        successors=_freeze_lists(successors),
        predecessors=_freeze_lists(predecessors),
        successor_edges=_freeze_lists(successor_edges),
        predecessor_edges=_freeze_lists(predecessor_edges),
    )


def _block_name(block: str | Block) -> str:
    if isinstance(block, Block):
        return block.name
    return block


def _append_unique(items: list[str], item: str) -> None:
    if item not in items:
        items.append(item)


def _freeze_lists(mapping: dict[K, list[V]]) -> dict[K, tuple[V, ...]]:
    return {key: tuple(value) for key, value in mapping.items()}
