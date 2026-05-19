from reg_alloc_toy import (
    Branch,
    CondBranch,
    Function,
    Return,
    Value,
    analyze_liveness,
)
from tests.helpers import build_sum_function


def test_liveness_handles_block_arguments_in_sum_function() -> None:
    live = analyze_liveness(build_sum_function())

    assert _names(live.block("entry").live_in) == ("n",)
    assert _names(live.block("entry").live_out) == ("n",)

    assert _names(live.block("loop").live_in) == ()
    assert _names(live.block("loop").live_out) == ("acc", "i")

    assert _names(live.block("body").live_in) == ()
    assert _names(live.block("body").live_out) == ("i2", "acc2")

    assert _names(live.block("exit").live_in) == ()
    assert _names(live.block("exit").live_out) == ()


def test_liveness_records_edge_live_out_sets() -> None:
    live = analyze_liveness(build_sum_function())

    assert _names(live.edge("entry", "loop").live_out) == ("n",)
    assert _names(live.edge("loop", "exit", 0).live_out) == ("acc",)
    assert _names(live.edge("loop", "body", 1).live_out) == ("i", "acc")
    assert _names(live.edge("body", "loop").live_out) == ("i2", "acc2")


def test_liveness_propagates_values_through_successors() -> None:
    func = Function("live_through", ["x", "c"])
    entry = func.block("entry")
    entry.terminate(CondBranch("c", "left", (), "right", ()))
    left = func.block("left")
    left.terminate(Branch("exit"))
    right = func.block("right")
    right.terminate(Branch("exit"))
    exit_block = func.block("exit")
    exit_block.terminate(Return("x"))

    live = analyze_liveness(func)

    assert _names(live.block("exit").live_in) == ("x",)
    assert _names(live.block("left").live_in) == ("x",)
    assert _names(live.block("right").live_in) == ("x",)
    assert _names(live.block("entry").live_in) == ("c", "x")
    assert _names(live.block("entry").live_out) == ("x",)


def test_liveness_ignores_unreachable_blocks() -> None:
    func = Function("with_dead_block", ["x"])
    entry = func.block("entry")
    entry.terminate(Return())
    dead = func.block("dead")
    dead.terminate(Return("x"))

    live = analyze_liveness(func)

    assert _names(live.block("entry").live_in) == ()
    assert _names(live.block("entry").live_out) == ()
    assert _names(live.block(dead).live_in) == ()
    assert _names(live.block(dead).live_out) == ()


def _names(values: tuple[Value, ...]) -> tuple[str, ...]:
    return tuple(value.name for value in values)
