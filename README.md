# reg-alloc-toy

A small Python playground for learning compiler backend register allocation.

Current scope:

- SSA-like IR values, instructions, blocks, and functions
- Block arguments instead of explicit `phi` instructions
- Basic structural verifier
- CFG predecessor/successor analysis
- SSA def/use analysis
- Pretty printer

Example:

```python
from reg_alloc_toy import Branch, CondBranch, Function, Return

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

func.verify()
print(func)
```

Output:

```text
func @sum(%n):

entry:
  br loop(%n, 0)

loop(%i, %acc):
  %done = eq %i, 0
  condbr %done, exit(%acc), body(%i, %acc)

body(%i.body, %acc.body):
  %acc2 = add %acc.body, %i.body
  %i2 = sub %i.body, 1
  br loop(%i2, %acc2)

exit(%result):
  ret %result
```

Analysis helpers:

```python
from reg_alloc_toy import analyze_def_use, build_cfg

cfg = build_cfg(func)
print(cfg.successors_of("loop"))      # ("exit", "body")
print(cfg.predecessors_of("loop"))    # ("entry", "body")

du = analyze_def_use(func)
print(du.definition_of("done").kind)  # instr_result
print([use.block for use in du.uses_of("acc2")])
```

Run tests:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```
