# Liveness

一个 SSA value 是 live 的，意思是：从当前点往后走，存在某条控制流路径会再次用到它，所以它现在还不能被丢掉。

对寄存器分配来说，这句话等价于：live 的 value 还需要占一个寄存器，或者至少需要保存在某个地方。

liveness analysis 的目标是回答：
- 在每个 block 入口，哪些 value 必须已经可用？
- 在每个 block 出口，哪些 value 还必须保留？
- 在每条 CFG edge 上，哪些 value 必须带过去？

例如当前代码最终拿到的是

```
Liveness(
    blocks={
        "entry": BlockLiveness(...),
        "loop": BlockLiveness(...),
    },
    edges={
        ("entry", "loop", 0): EdgeLiveness(...),
    },
)
```

也就是包含 block-level liveness, edge-level liveness


block-level liveness 获取进入/退出 block 时还存活的 Value

对一个 block B:

```
live_in[B]  = 进入 block B 时还活着的值
live_out[B] = 离开 block B 时还活着的值
```

经典公式是

```
live_in[B] = use[B] ∪ (live_out[B] - def[B])
```
意思是：
- block 里使用的未定义的 value，必须从入口带进来
- block 出口还活着、并且没有在本 block 里重新定义的 value，也必须从入口带进来

## Analysis

遍历顺序上，liveness 是 backward analysis，信息从 successor 流回 predecessor，所以可以用：

```
for block_name in cfg.postorder:
    ...
```

为什么它是 backward analysis

因为一个 value 是否 live，取决于"未来会不会用到它"

也就是说，信息流向是：successor -> predecessor

例如：entry -> loop -> exit

如果 exit 里要用 %x，那么 %x 可能需要从 loop 活出去，也可能继续要求从 entry 活出去。

所以 liveness 不是从入口往后推，而是从出口往前推。


## Example

对于 `build_sum_function` 结果是

```
entry live_in:  %n
entry live_out: %n

loop live_in:   empty
loop live_out:  %acc, %i

body live_in:   empty
body live_out:  %i2, %acc2

exit live_in:   empty
exit live_out:  empty
```


## block arguments IR 带来的特殊点

普通 IR 里可能会直接写 phi：

```
%x = phi ...
```


但当前 IR 是 block arguments, 要做成 edge-aware liveness, 不能直接用普通公式：

```
live_out[B] = union live_in[successor]
```

因为 block arguments 有特殊语义：

```
body:
  br loop(%i2, %acc2)

loop(%i, %acc):
  ...
```

在 body -> loop 这条 edge 上，真正需要从 body 活出去的是：

```
%i2
%acc2
```

不是 loop 里的 `%i` `%acc`, `%i / %acc` 是目标 block 的参数，是进入 loop 后新绑定出来的 SSA value

所以这一步最重要的逻辑是：

```
edge_live_out[P -> S] = edge_args[P -> S] ∪ live_in[S]
```

live_out[pred] = 所有 outgoing edge_live_out 的并集

EdgeLiveness 表示某一条具体 CFG edge 被执行时，需要保持活跃的 value

## 应用

liveness 最直接服务寄存器分配。

如果两个 value 在同一位置同时 live，它们就不能使用同一个物理寄存器。

例如某个点上 live = {%a, %b, %c}

那说明， %a、%b、%c 在这个点都还需要保留

所以它们之间会形成 interference

```
%a -- %b
%a -- %c
%b -- %c
```

下一步的 interference graph 就是基于 liveness 做出来的。


