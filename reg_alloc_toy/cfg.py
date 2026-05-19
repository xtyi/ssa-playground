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

    pred: str # 前驱 block 名称
    succ: str # 后继 block 名称
    args: tuple[Operand, ...] # 沿这条边传给目标 block arguments 的参数
    index: int # 这条边在 terminator successor 列表里的位置, 对于 condbr, 0 means true target, 1 means false target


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
    reachable: tuple[str, ...] # 从 entry 能到达的 block
    unreachable: tuple[str, ...] # 从 entry 到不了的 block
    postorder: tuple[str, ...] # DFS 后序遍历结果
    reverse_postorder: tuple[str, ...] # postorder 反过来

    def successors_of(self, block: str | Block) -> tuple[str, ...]:
        return self.successors.get(_block_name(block), ())

    def predecessors_of(self, block: str | Block) -> tuple[str, ...]:
        return self.predecessors.get(_block_name(block), ())

    def successor_edges_of(self, block: str | Block) -> tuple[CFGEdge, ...]:
        return self.successor_edges.get(_block_name(block), ())

    def predecessor_edges_of(self, block: str | Block) -> tuple[CFGEdge, ...]:
        return self.predecessor_edges.get(_block_name(block), ())

    def is_reachable(self, block: str | Block) -> bool:
        return _block_name(block) in self.reachable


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

    frozen_successors = _freeze_lists(successors)
    frozen_predecessors = _freeze_lists(predecessors)
    frozen_successor_edges = _freeze_lists(successor_edges)
    frozen_predecessor_edges = _freeze_lists(predecessor_edges)

    visited, postorder = _dfs_order(
        blocks,
        blocks[0] if blocks else None,
        frozen_successors,
    )
    reachable_set = set(visited)
    reachable = tuple(block for block in blocks if block in reachable_set)
    unreachable = tuple(block for block in blocks if block not in reachable_set)

    return CFG(
        blocks=blocks,
        entry=blocks[0] if blocks else None,
        edges=tuple(edges),
        successors=frozen_successors,
        predecessors=frozen_predecessors,
        successor_edges=frozen_successor_edges,
        predecessor_edges=frozen_predecessor_edges,
        reachable=reachable,
        unreachable=unreachable,
        postorder=postorder,
        reverse_postorder=tuple(reversed(postorder)),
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


def _dfs_order(
    blocks: tuple[str, ...],
    entry: str | None,
    successors: dict[str, tuple[str, ...]],
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    if entry is None:
        return (), ()

    known_blocks = set(blocks)
    visited: set[str] = set()
    reachable: list[str] = []
    postorder: list[str] = []

    def visit(block: str) -> None:
        if block in visited or block not in known_blocks:
            return
        visited.add(block)
        reachable.append(block)
        for succ in successors.get(block, ()):
            visit(succ)
        postorder.append(block)

    visit(entry)
    return tuple(reachable), tuple(postorder)
