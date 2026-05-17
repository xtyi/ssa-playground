from reg_alloc_toy import Branch, CondBranch, Function, Return


def build_sum_function() -> Function:
    func = Function("sum", ["n"])

    entry = func.block("entry")
    entry.terminate(Branch("loop", ["n", 0]))

    loop = func.block("loop", ["i", "acc"])
    loop.add("done", "eq", ["i", 0])
    loop.terminate(CondBranch("done", "exit", ["acc"], "body", ["i", "acc"]))

    body = func.block("body", ["i.body", "acc.body"])
    body.add("acc2", "add", ["acc.body", "i.body"])
    body.add("i2", "sub", ["i.body", 1])
    body.terminate(Branch("loop", ["i2", "acc2"]))

    exit_block = func.block("exit", ["result"])
    exit_block.terminate(Return("result"))

    return func
