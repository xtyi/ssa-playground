import pytest

from reg_alloc_toy import Branch, CondBranch, Function, Return, VerifyError
from tests.helpers import build_sum_function


def test_sum_function_pretty_prints_and_verifies() -> None:
    func = build_sum_function()
    func.verify()

    assert str(func) == "\n".join(
        [
            "func @sum(%n):",
            "",
            "entry:",
            "  br loop(%n, 0)",
            "",
            "loop(%i, %acc):",
            "  %done = eq %i, 0",
            "  condbr %done, exit(%acc), body(%i, %acc)",
            "",
            "body(%i.body, %acc.body):",
            "  %acc2 = add %acc.body, %i.body",
            "  %i2 = sub %i.body, 1",
            "  br loop(%i2, %acc2)",
            "",
            "exit(%result):",
            "  ret %result",
        ]
    )


def test_rejects_duplicate_ssa_value_names() -> None:
    func = Function("bad", ["x"])
    entry = func.block("entry")
    entry.add("x", "id", [0])
    entry.terminate(Return("x"))

    with pytest.raises(VerifyError, match="defined more than once"):
        func.verify()


def test_rejects_branch_argument_count_mismatch() -> None:
    func = Function("bad")
    entry = func.block("entry")
    entry.terminate(Branch("exit", [1]))
    exit_block = func.block("exit")
    exit_block.terminate(Return())

    with pytest.raises(VerifyError, match="passes 1 args"):
        func.verify()


def test_rejects_undefined_value_use() -> None:
    func = Function("bad")
    entry = func.block("entry")
    entry.terminate(Return("missing"))

    with pytest.raises(VerifyError, match="undefined value %missing"):
        func.verify()
