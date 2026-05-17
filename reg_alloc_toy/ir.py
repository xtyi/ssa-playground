"""Minimal SSA-like IR definitions.

The IR uses block arguments instead of phi instructions. Each SSA value is
represented by a name and can be used like a virtual register in later passes.
"""

from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Iterable, Protocol


_NAME_RE = re.compile(r"^[A-Za-z_.$][A-Za-z0-9_.$]*$")


class VerifyError(Exception):
    """Raised when an IR object violates basic structural rules."""


def _normalize_name(name: str, *, prefix: str | None = None) -> str:
    if not isinstance(name, str):
        raise TypeError(f"name must be a string, got {type(name).__name__}")
    if prefix and name.startswith(prefix):
        name = name[1:]
    if not _NAME_RE.match(name):
        raise ValueError(f"invalid IR name: {name!r}")
    return name


@dataclass(frozen=True, order=True)
class Value:
    """An SSA value, printed with a leading '%'."""

    name: str

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "name", _normalize_name(self.name, prefix="%")
        )

    def __str__(self) -> str:
        return f"%{self.name}"


@dataclass(frozen=True, order=True)
class IntLiteral:
    """A signed integer literal operand."""

    value: int

    def __post_init__(self) -> None:
        if not isinstance(self.value, int):
            raise TypeError(
                f"integer literal must be an int, got {type(self.value).__name__}"
            )

    def __str__(self) -> str:
        return str(self.value)


Operand = Value | IntLiteral
OperandLike = Operand | int | str


def operand(value: OperandLike) -> Operand:
    if isinstance(value, (Value, IntLiteral)):
        return value
    if isinstance(value, int):
        return IntLiteral(value)
    if isinstance(value, str):
        return Value(value)
    raise TypeError(f"unsupported operand: {value!r}")


def operands(values: Iterable[OperandLike]) -> tuple[Operand, ...]:
    return tuple(operand(value) for value in values)


def _format_operands(values: Iterable[Operand]) -> str:
    return ", ".join(str(value) for value in values)


def _used_values(values: Iterable[Operand]) -> tuple[Value, ...]:
    return tuple(value for value in values if isinstance(value, Value))


class HasUses(Protocol):
    def used_values(self) -> tuple[Value, ...]:
        ...


@dataclass(frozen=True)
class Instr:
    """A non-terminator instruction that defines exactly one SSA value."""

    result: Value
    opcode: str
    args: tuple[Operand, ...] = ()

    def __init__(
        self,
        result: str | Value,
        opcode: str,
        args: Iterable[OperandLike] = (),
    ) -> None:
        object.__setattr__(self, "result", operand(result))
        if not isinstance(self.result, Value):
            raise TypeError("instruction result must be an SSA value")
        object.__setattr__(self, "opcode", _normalize_name(opcode))
        object.__setattr__(self, "args", operands(args))

    def used_values(self) -> tuple[Value, ...]:
        return _used_values(self.args)

    def __str__(self) -> str:
        if self.args:
            return f"{self.result} = {self.opcode} {_format_operands(self.args)}"
        return f"{self.result} = {self.opcode}"


@dataclass(frozen=True)
class BlockTarget:
    """A control-flow edge with arguments passed to the destination block."""

    name: str
    args: tuple[Operand, ...] = ()

    def __init__(self, name: str, args: Iterable[OperandLike] = ()) -> None:
        object.__setattr__(self, "name", _normalize_name(name))
        object.__setattr__(self, "args", operands(args))

    def used_values(self) -> tuple[Value, ...]:
        return _used_values(self.args)

    def __str__(self) -> str:
        return f"{self.name}({_format_operands(self.args)})"


class Terminator(HasUses, Protocol):
    def successors(self) -> tuple[BlockTarget, ...]:
        ...


@dataclass(frozen=True)
class Branch:
    target: BlockTarget

    def __init__(self, target: str, args: Iterable[OperandLike] = ()) -> None:
        object.__setattr__(self, "target", BlockTarget(target, args))

    def successors(self) -> tuple[BlockTarget, ...]:
        return (self.target,)

    def used_values(self) -> tuple[Value, ...]:
        return self.target.used_values()

    def __str__(self) -> str:
        return f"br {self.target}"


@dataclass(frozen=True)
class CondBranch:
    cond: Operand
    true_target: BlockTarget
    false_target: BlockTarget

    def __init__(
        self,
        cond: OperandLike,
        true_target: str,
        true_args: Iterable[OperandLike],
        false_target: str,
        false_args: Iterable[OperandLike],
    ) -> None:
        object.__setattr__(self, "cond", operand(cond))
        object.__setattr__(
            self, "true_target", BlockTarget(true_target, true_args)
        )
        object.__setattr__(
            self, "false_target", BlockTarget(false_target, false_args)
        )

    def successors(self) -> tuple[BlockTarget, ...]:
        return (self.true_target, self.false_target)

    def used_values(self) -> tuple[Value, ...]:
        return (
            _used_values((self.cond,))
            + self.true_target.used_values()
            + self.false_target.used_values()
        )

    def __str__(self) -> str:
        return f"condbr {self.cond}, {self.true_target}, {self.false_target}"


@dataclass(frozen=True)
class Return:
    value: Operand | None = None

    def __init__(self, value: OperandLike | None = None) -> None:
        object.__setattr__(self, "value", None if value is None else operand(value))

    def successors(self) -> tuple[BlockTarget, ...]:
        return ()

    def used_values(self) -> tuple[Value, ...]:
        if self.value is None:
            return ()
        return _used_values((self.value,))

    def __str__(self) -> str:
        if self.value is None:
            return "ret"
        return f"ret {self.value}"


@dataclass
class Block:
    """A basic block with SSA parameters, instructions, and one terminator."""

    name: str
    params: tuple[Value, ...] = ()
    instrs: list[Instr] | None = None
    term: Terminator | None = None

    def __init__(self, name: str, params: Iterable[str | Value] = ()) -> None:
        self.name = _normalize_name(name)
        self.params = tuple(operand(param) for param in params)
        if not all(isinstance(param, Value) for param in self.params):
            raise TypeError("block parameters must be SSA values")
        self.instrs = []
        self.term = None

    def add(
        self,
        result: str | Value,
        opcode: str,
        args: Iterable[OperandLike] = (),
    ) -> Value:
        if self.term is not None:
            raise ValueError(f"cannot add instruction after terminator in {self.name}")
        instr = Instr(result, opcode, args)
        self.instrs.append(instr)
        return instr.result

    def terminate(self, term: Terminator) -> Terminator:
        if self.term is not None:
            raise ValueError(f"block {self.name} already has a terminator")
        self.term = term
        return term

    def successors(self) -> tuple[BlockTarget, ...]:
        if self.term is None:
            return ()
        return self.term.successors()

    def __str__(self) -> str:
        header = self.name
        if self.params:
            header += f"({_format_operands(self.params)})"
        lines = [f"{header}:"]
        for instr in self.instrs:
            lines.append(f"  {instr}")
        if self.term is not None:
            lines.append(f"  {self.term}")
        return "\n".join(lines)


class Function:
    """A function containing an ordered list of basic blocks."""

    name: str
    params: tuple[Value, ...]
    blocks: list[Block]
    _block_by_name: dict[str, Block]

    def __init__(self, name: str, params: Iterable[str | Value] = ()) -> None:
        self.name = _normalize_name(name, prefix="@")
        self.params = tuple(operand(param) for param in params)
        if not all(isinstance(param, Value) for param in self.params):
            raise TypeError("function parameters must be SSA values")
        self.blocks = []
        self._block_by_name = {}

    def block(self, name: str, params: Iterable[str | Value] = ()) -> Block:
        block = Block(name, params)
        self.add_block(block)
        return block

    def add_block(self, block: Block) -> None:
        if block.name in self._block_by_name:
            raise ValueError(f"duplicate block name: {block.name}")
        self.blocks.append(block)
        self._block_by_name[block.name] = block

    def get_block(self, name: str) -> Block:
        return self._block_by_name[_normalize_name(name)]

    def verify(self) -> None:
        errors: list[str] = []
        defined: dict[str, str] = {}

        # 记录每个 SSA 值在哪里被定义，并检查是否重复定义。
        def define(value: Value, where: str) -> None:
            previous = defined.get(value.name)
            if previous is not None:
                errors.append(
                    f"{value} is defined more than once: {previous}, {where}"
                )
            else:
                defined[value.name] = where

        # 函数参数也是 SSA 值定义，先加入定义表。
        for value in self.params:
            define(value, f"function @{self.name} parameter")

        # 收集所有基本块参数和指令结果，检查每个 SSA 值只定义一次。
        for block in self.blocks:
            for value in block.params:
                define(value, f"block {block.name} parameter")
            for instr in block.instrs:
                define(instr.result, f"instruction in block {block.name}")

        # 记录已声明的基本块名称，用来验证分支目标是否存在。
        known_blocks = set(self._block_by_name)

        for block in self.blocks:
            # 每个基本块必须以终结指令结束，比如 br、condbr 或 ret。
            if block.term is None:
                errors.append(f"block {block.name} has no terminator")
                continue

            # 检查普通指令使用到的 SSA 值是否已经被定义。
            for instr in block.instrs:
                _verify_uses(errors, instr, defined, f"instruction {instr}")

            # 检查终结指令使用到的 SSA 值是否已经被定义。
            _verify_uses(errors, block.term, defined, f"terminator in {block.name}")

            # 检查每条控制流边的目标块是否存在，参数数量是否匹配目标块参数。
            for target in block.successors():
                if target.name not in known_blocks:
                    errors.append(
                        f"block {block.name} branches to unknown block {target.name}"
                    )
                    continue
                dest = self._block_by_name[target.name]
                if len(target.args) != len(dest.params):
                    errors.append(
                        f"edge {block.name} -> {target.name} passes "
                        f"{len(target.args)} args, but {target.name} expects "
                        f"{len(dest.params)}"
                    )

        if errors:
            raise VerifyError("\n".join(errors))

    def __str__(self) -> str:
        lines = [f"func @{self.name}({_format_operands(self.params)}):"]
        for block in self.blocks:
            lines.append("")
            lines.append(str(block))
        return "\n".join(lines)


def _verify_uses(
    errors: list[str],
    node: HasUses,
    defined: dict[str, str],
    where: str,
) -> None:
    for value in node.used_values():
        if value.name not in defined:
            errors.append(f"{where} uses undefined value {value}")
