from reg_alloc_toy import analyze_def_use, block_def_use
from tests.helpers import build_sum_function


def test_analyze_def_use_records_definitions() -> None:
    info = analyze_def_use(build_sum_function())

    assert sorted(info.definitions) == [
        "acc",
        "acc.body",
        "acc2",
        "done",
        "i",
        "i.body",
        "i2",
        "n",
        "result",
    ]
    assert info.definition_of("n").kind == "function_param"
    assert info.definition_of("i").kind == "block_param"
    assert info.definition_of("done").kind == "instr_result"
    assert info.definition_of("%acc2").block == "body"


def test_analyze_def_use_records_use_sites() -> None:
    info = analyze_def_use(build_sum_function())

    assert [(use.kind, use.block, use.text) for use in info.uses_of("i")] == [
        ("instr", "loop", "%done = eq %i, 0"),
        ("terminator", "loop", "condbr %done, exit(%acc), body(%i, %acc)"),
    ]
    assert [(use.kind, use.block) for use in info.uses_of("acc2")] == [
        ("terminator", "body"),
    ]
    assert info.uses_of("result")[0].text == "ret %result"


def test_block_def_use_splits_local_defs_from_external_uses() -> None:
    func = build_sum_function()
    loop = func.get_block("loop")
    body = func.get_block("body")

    loop_info = block_def_use(loop)
    body_info = block_def_use(body)

    assert tuple(str(value) for value in loop_info.defs) == (
        "%i",
        "%acc",
        "%done",
    )
    assert loop_info.uses == ()
    assert tuple(str(value) for value in loop_info.all_uses) == (
        "%i",
        "%done",
        "%acc",
        "%i",
        "%acc",
    )

    assert tuple(str(value) for value in body_info.defs) == (
        "%i.body",
        "%acc.body",
        "%acc2",
        "%i2",
    )
    assert body_info.uses == ()


def test_function_def_use_exposes_per_block_summaries() -> None:
    info = analyze_def_use(build_sum_function())

    entry_info = info.block("entry")

    assert tuple(str(value) for value in entry_info.defs) == ()
    assert tuple(str(value) for value in entry_info.uses) == ("%n",)
    assert tuple(str(value) for value in entry_info.all_uses) == ("%n",)
