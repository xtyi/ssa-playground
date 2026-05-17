from reg_alloc_toy import Branch, CondBranch, Function, Return, build_cfg
from tests.helpers import build_sum_function


def test_cfg_indexes_successors_and_predecessors() -> None:
    cfg = build_cfg(build_sum_function())

    assert cfg.blocks == ("entry", "loop", "body", "exit")
    assert cfg.entry == "entry"
    assert cfg.successors == {
        "entry": ("loop",),
        "loop": ("exit", "body"),
        "body": ("loop",),
        "exit": (),
    }
    assert cfg.predecessors == {
        "entry": (),
        "loop": ("entry", "body"),
        "body": ("loop",),
        "exit": ("loop",),
    }


def test_cfg_preserves_concrete_edges_and_edge_arguments() -> None:
    cfg = build_cfg(build_sum_function())

    assert [(edge.pred, edge.succ, edge.index) for edge in cfg.edges] == [
        ("entry", "loop", 0),
        ("loop", "exit", 0),
        ("loop", "body", 1),
        ("body", "loop", 0),
    ]
    assert tuple(str(arg) for arg in cfg.edges[0].args) == ("%n", "0")
    assert tuple(str(arg) for arg in cfg.edges[2].args) == ("%i", "%acc")


def test_cfg_deduplicates_successor_names_but_keeps_duplicate_edges() -> None:
    func = Function("diamond", ["c", "x", "y"])
    entry = func.block("entry")
    entry.terminate(CondBranch("c", "join", ["x"], "join", ["y"]))
    join = func.block("join", ["v"])
    join.terminate(Return("v"))

    cfg = build_cfg(func)

    assert cfg.successors_of("entry") == ("join",)
    assert cfg.predecessors_of("join") == ("entry",)
    assert [(edge.succ, tuple(str(arg) for arg in edge.args)) for edge in cfg.edges] == [
        ("join", ("%x",)),
        ("join", ("%y",)),
    ]


def test_cfg_accepts_block_objects_in_lookup_helpers() -> None:
    func = Function("simple")
    entry = func.block("entry")
    entry.terminate(Branch("exit"))
    exit_block = func.block("exit")
    exit_block.terminate(Return())

    cfg = build_cfg(func)

    assert cfg.successors_of(entry) == ("exit",)
    assert cfg.predecessors_of(exit_block) == ("entry",)
