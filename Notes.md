# Learn Notes


## dataclass

```py
@dataclass(frozen=True, order=True)
class Value:
    name: str
```

dataclass 的作用是：根据类里声明的字段自动生成一些样板方法，比如：

```py
Value("x")
repr(Value("x"))
Value("x") == Value("x")
```

也就是说，它会根据 `name: str` 自动生成类似 `__init__`, `__repr__`, `__eq__` 等方法

`frozen=True` 表示对象创建后不可修改，类似不可变对象

所以后面的 `__post_init__` 里不能直接写 `self.name = ...`, 必须用

`object.__setattr__(self, "name", ...)`

这是在不可变对象初始化阶段做规范化处理

`order=True`, 表示自动生成排序比较方法，比如 `__lt__`, `__le__`, `__gt__`, `__ge__`

对于 Value 来说，会按字段顺序比较，也就是按 name 比较

```py
Value("a") < Value("b")  # True
```

## Protocol

Protocol 的作用是做结构化类型检查，也就是 Python 里的“静态 duck typing”


```py
class HasUses(Protocol):
    def used_values(self) -> tuple[Value, ...]:
        ...
```

意思是：只要一个对象有这个方法, 类型检查器就可以认为它是 HasUses，即使它没有显式继承 HasUses。

它的主要用途是表达一类能力：这个对象能告诉你它使用了哪些 SSA value。

Protocol 还可以组合

```py
class Terminator(HasUses, Protocol):
    def successors(self) -> tuple[BlockTarget, ...]:
        ...
```

满足 Terminator 的，不仅要满足 HasUses，还要满足有 Terminator 指定的 successors 函数


## Block Arguments & Phi Inst

block arguments 和 phi 的区别，本质上是同一个 SSA 语义的两种表达方式

传统 phi 写法

```
then:
  br merge

else:
  br merge

merge:
  %x = phi [then: %a], [else: %b]
  ret %x
```

block arguments 写法：

```
then:
  br merge(%a)

else:
  br merge(%b)

merge(%x):
  ret %x
```

phi 把“根据前驱选择值”的逻辑放在目标 block 开头

block arguments 把这个逻辑拆成两部分：目标 block 声明参数，前驱 terminator 传实参。

block arguments 把这个关系放到了 CFG edge 上

对 liveness 来说，phi 的操作数语义其实发生在 incoming edge 上，而不是普通指令位置；block arguments 把这个 edge-use 显式写出来。

对后续寄存器分配和 out-of-SSA 来说，block arguments 更自然地变成 edge 上的 parallel copy。

表达能力基本等价，主要是 IR 设计风格不同。


## SSA

SSA IR 可以理解成两层信息叠在一起：
- 数据流：值从哪里定义，在哪里使用。
- 控制流：程序可能按什么路径执行。

寄存器分配同时依赖这两层：一个值是否需要占寄存器，取决于它从定义点到使用点之间跨过哪些控制流路径。

def-use chain：从一个定义找到所有使用点

use-def chain：从一个使用点找到它来自哪个定义

SSA 的好处是数据流很清楚

## Basic Block

CFG 的基本单位是 basic block。

特点:
- 只能从 block 开头进入。
- 中间不会跳转出去。
- 最后一条必须是 terminator，比如 br、condbr、ret。
- 控制流只发生在 terminator 上。

## Terminator

Terminator 决定控制流接下来去哪里

```
br loop(%i2, %acc2)
```

无条件跳转

```
condbr %done, exit(%acc), body(%i, %acc)
```

条件跳转

```
ret %result
```

函数返回，没有后继 block

在我们的 toy IR 里，terminator 还负责给目标 block 传参数，这就是 block arguments 风格

## CFG

CFG 是 Control Flow Graph, 控制流图
- node：basic block
- edge：从一个 block 的 terminator 指向另一个 block 的控制流跳转


```
entry:
  br loop(%n, 0)

loop(%i, %acc):
  condbr %done, exit(%acc), body(%i, %acc)

body(%i.body, %acc.body):
  br loop(%i2, %acc2)

exit(%result):
  ret %result
```

CFG 是

```
entry -> loop
loop  -> exit
loop  -> body
body  -> loop
exit  -> none
```

![DAG](image.png)

## Successor 和 Predecessor

```
A -> B
```

B 是 A 的 successor
A 是 B 的 predecessor


```
successors(entry) = { loop }
successors(loop)  = { exit, body }
successors(body)  = { loop }
successors(exit)  = {}

predecessors(entry)  = {}
predecessors(loop) = { entry, body }
predecessors(body) = { loop }
predecessors(exit) = { loop }
```

entry block 是函数入口，通常是第一个 block。

## Reachability

一个 block 如果能从 entry 走到，就叫 reachable。

## Loop 和 Back Edge

如果 CFG 里有边回到前面的控制点，就形成循环

```
body -> loop
```

这类边通常叫 back edge。循环对寄存器分配很重要，因为循环里的值使用频率更高，spill 成本通常更大。

## Dominance

dominance 是 SSA 里非常重要的 CFG 概念。

如果从 entry 到 B 的所有路径都必须经过 A，那么 A dominates B

例如

```
entry -> loop -> body
```

entry dominates 所有 block

loop dominates body，因为进入 body 必须先经过 loop


SSA verifier 通常会检查, 一个 value 的定义必须 dominate 它的普通使用点, 否则可能存在一条路径使用了还没定义的值


## Critical Edge

如果一条边 `A -> B`

A 有多个 successors
B 有多个 predecessors

那么它叫 critical edge, critical 严重，危机，这里表示这条边很麻烦

critical edge 在后端很麻烦，因为你想在这条边上插入 move/spill/reload，却没有一个独占的位置

例如下面这个例子

```
A:
  condbr %c, B, C

D:
  br B

B:
  ...
```

这里 A -> B 是 critical edge，因为：

A 有多个后继：B、C
B 有多个前驱：A、D

现在假设我们想在: 只有从 A 跳到 B 时, 执行一条 move `copy r1, r2`

你放在哪里？

不能放在 A 末尾：因为这样走 A -> C 时也会执行 copy，污染了另一条路径。

也不能放在 B 开头：因为这样从 D -> B 进来也会执行 copy，污染了另一个前驱。

所以 A -> B 这条边“临界”的地方在于：它没有一个天然的位置可以插入 edge-specific code。

解决办法是 split critical edge：真实编译器经常会先做 critical edge splitting，插入一个中间 block

```
A:
  condbr %c, A_to_B, C

A_to_B:
  copy r1, r2
  br B

D:
  br B

B:
  ...
```

现在 A_to_B 这个新 block 只属于 A -> B 这条边，插入 move/spill/reload 都安全。



## 为什么 CFG 对寄存器分配重要

寄存器分配需要知道一个值什么时候还活着。

```
%acc2 = add %acc.body, %i.body
br loop(%i2, %acc2)
```

%acc2 在 body 末尾仍然 live，因为它被传给了 loop

所以 liveness 不是只看线性指令顺序，还必须沿 CFG 边传播：

```
live_out(block) 取决于 successor 的 live_in
live_in(block) 取决于本 block 的 uses 和 defs
```


## RPO

RPO: Reverse Post Order

RPO 的作用是给你一个“从入口往出口走”的稳定处理顺序

对 forward data-flow analysis，比如 dominator、可达性传播、常量传播，RPO 往往能让信息更快从前驱流到后继，减少迭代次数

RPO 经常用，是因为它比 DFS 前序更接近 “控制流上的自然执行顺序”，尤其适合 forward data-flow analysis

```python
# DFS 前序大概是：进入 block 时立刻记录
reachable.append(block)

# postorder 是：所有 successor 访问完之后才记录
postorder.append(block)

# RPO 是 postorder 反过来
reverse_postorder = tuple(reversed(postorder))
```

区别在于 DFS 前序会过早访问 join block

```
entry
 ├── then
 │    └── merge
 └── else
      └── merge
```


如果用 DFS 前序，顺序可能是：

```
entry, then, merge, else
```

问题是：merge 被处理时，else 还没处理。可是 merge 的输入通常依赖所有 predecessor：

所以 forward analysis 里，merge 第一次处理时拿到的是不完整信息，后面 else 更新后还得再处理 merge。

而 RPO 通常会得到：

```
entry, then, else, merge
```

重点不是 then/else 谁先，而是：merge 会排在两个 predecessor 后面。

这就是 RPO 的价值：对大多数非循环边，RPO 会让 predecessor 出现在 successor 前面。

循环里 RPO 也不是魔法。比如

```
entry -> loop -> body -> loop
```

body -> loop 是 back edge，不可能让所有边都满足“前驱在后继之前”。但 RPO 通常会让 loop header 靠前：

```
entry, loop, body, exit
```

这正好符合循环分析常见需求：先处理 loop header，再处理 loop body，后续通过迭代吸收 back edge 带来的信息


