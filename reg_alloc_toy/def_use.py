"""Definition/use analysis for the toy SSA-like IR."""

from __future__ import annotations

from dataclasses import dataclass

from .ir import Block, Function, HasUses, Value


@dataclass(frozen=True)
class Definition:
    value: Value
    kind: str
    block: str | None
    index: int


@dataclass(frozen=True)
class Use:
    value: Value
    kind: str
    block: str
    index: int
    text: str


@dataclass(frozen=True)
class BlockDefUse:
    block: str
    defs: tuple[Value, ...]
    uses: tuple[Value, ...]
    all_uses: tuple[Value, ...]


@dataclass(frozen=True)
class DefUse:
    definitions: dict[str, Definition]
    uses: dict[str, tuple[Use, ...]]
    blocks: dict[str, BlockDefUse]

    def definition_of(self, value: str | Value) -> Definition | None:
        return self.definitions.get(_value_name(value))

    def uses_of(self, value: str | Value) -> tuple[Use, ...]:
        return self.uses.get(_value_name(value), ())

    def block(self, name: str | Block) -> BlockDefUse:
        if isinstance(name, Block):
            name = name.name
        return self.blocks[name]


def analyze_def_use(func: Function) -> DefUse:
    definitions: dict[str, Definition] = {}
    uses_by_value: dict[str, list[Use]] = {}
    blocks = {
        block.name: block_def_use(block)
        for block in func.blocks
    }

    for index, value in enumerate(func.params):
        _define(
            definitions,
            Definition(value=value, kind="function_param", block=None, index=index),
        )

    for block in func.blocks:
        for index, value in enumerate(block.params):
            _define(
                definitions,
                Definition(
                    value=value,
                    kind="block_param",
                    block=block.name,
                    index=index,
                ),
            )

        for index, instr in enumerate(block.instrs):
            _define(
                definitions,
                Definition(
                    value=instr.result,
                    kind="instr_result",
                    block=block.name,
                    index=index,
                ),
            )
            for value in instr.used_values():
                _add_use(
                    uses_by_value,
                    Use(
                        value=value,
                        kind="instr",
                        block=block.name,
                        index=index,
                        text=str(instr),
                    ),
                )

        if block.term is not None:
            for value in block.term.used_values():
                _add_use(
                    uses_by_value,
                    Use(
                        value=value,
                        kind="terminator",
                        block=block.name,
                        index=-1,
                        text=str(block.term),
                    ),
                )

    return DefUse(
        definitions=definitions,
        uses={key: tuple(value) for key, value in uses_by_value.items()},
        blocks=blocks,
    )


def block_def_use(block: Block) -> BlockDefUse:
    defs: list[Value] = list(block.params)
    all_uses: list[Value] = []
    local_defs = {value.name for value in block.params}
    uses: list[Value] = []
    seen_uses: set[str] = set()

    for instr in block.instrs:
        _record_uses(instr, all_uses, uses, seen_uses, local_defs)
        defs.append(instr.result)
        local_defs.add(instr.result.name)

    if block.term is not None:
        _record_uses(block.term, all_uses, uses, seen_uses, local_defs)

    return BlockDefUse(
        block=block.name,
        defs=tuple(defs),
        uses=tuple(uses),
        all_uses=tuple(all_uses),
    )


def _record_uses(
    node: HasUses,
    all_uses: list[Value],
    uses: list[Value],
    seen_uses: set[str],
    local_defs: set[str],
) -> None:
    for value in node.used_values():
        all_uses.append(value)
        if value.name not in local_defs and value.name not in seen_uses:
            uses.append(value)
            seen_uses.add(value.name)


def _define(definitions: dict[str, Definition], definition: Definition) -> None:
    definitions[definition.value.name] = definition


def _add_use(uses_by_value: dict[str, list[Use]], use: Use) -> None:
    uses_by_value.setdefault(use.value.name, []).append(use)


def _value_name(value: str | Value) -> str:
    if isinstance(value, Value):
        return value.name
    if value.startswith("%"):
        return value[1:]
    return value
