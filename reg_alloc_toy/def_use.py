"""SSA-like IR 的定义/使用信息分析。"""

from __future__ import annotations

from dataclasses import dataclass

from .ir import Block, Function, HasUses, Value


@dataclass(frozen=True)
class Definition:
    """记录一个 SSA value 的定义位置和定义来源类型"""

    value: Value

    # Def 类型, function_param, block_param, instr_result
    kind: str

    # Def 所在的 block 的名称
    # 对于函数参数的话是 None
    block: str | None

    # Def 在函数, block 参数中的位置, 对于 instr_result, 表示 block 中指令的位置
    index: int


@dataclass(frozen=True)
class Use:
    """记录一个 SSA value 的一次使用位置"""

    value: Value

    # Use 类型, instr, terminator
    kind: str

    # Use 所在 block
    block: str

    # Use 在指令参数中的位置, 对于 terminator 是 -1
    index: int

    # 所在指令的字符串形式
    text: str


@dataclass(frozen=True)
class BlockDefUse:
    """记录单个基本块内的局部 def/use 摘要"""

    block: str
    defs: tuple[Value, ...]
    uses: tuple[Value, ...] # 只记录 block 外部定义的 Use
    all_uses: tuple[Value, ...] # 按顺序记录所有 Use


@dataclass(frozen=True)
class DefUse:
    """保存整个函数的 def/use 分析结果"""

    definitions: dict[str, Definition] # value's name -> Definition
    uses: dict[str, tuple[Use, ...]] # value's name -> Use
    blocks: dict[str, BlockDefUse] # block's name -> BlockDefUse

    def definition_of(self, value: str | Value) -> Definition | None:
        return self.definitions.get(_value_name(value))

    def uses_of(self, value: str | Value) -> tuple[Use, ...]:
        return self.uses.get(_value_name(value), ())

    def block(self, name: str | Block) -> BlockDefUse:
        if isinstance(name, Block):
            name = name.name
        return self.blocks[name]


def analyze_def_use(func: Function) -> DefUse:
    """分析整个函数，生成 SSA 定义表、使用点索引和基本块摘要"""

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
    """分析单个基本块内的定义和外部使用"""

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
