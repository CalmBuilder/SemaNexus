<!--
@Time    : 2026/12/02 11:44
@Author  : zhanglp8181
@File    : conversation-retrieval-plan.md
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
-->

# ReAct 智能体使用历史会话回答问题的方案 / Answering from past conversations

[中文](#中文) · [English](#english)

## 中文

本文记录一份历史设计方案，文中对实现状态的描述反映方案提出时的情况，当前状态应结合代码核对。

### 目标

方案提出时，智能体可以自行选择通过 SQL 查询数据，或从数据目录中检索并以文字回答。系统里还有从历史会话建立的语义图谱，`semanexus.retrieval.conversation` 可以搜索它，BEAM 基准也会对其评分，但当时智能体无法使用这一来源。

例如，用户询问“我们对速率限制作了什么决定”，答案可能存在于历史会话中。缺少会话检索时，智能体可能尝试查询与答案无关的表，或回答无法找到结果。

目标是让智能体根据每个问题选择搜索历史会话、搜索目录或执行 SQL，并可在回答前组合使用这些来源。由于多数部署没有会话记忆，方案默认关闭会话搜索，避免给模型提供缺少数据支持的工具选项。

### 方案结构

方案复用已有 `information_answers` 的设计。该设计由调用方在 `ToolContext` 上设置开关，开启后 `retrieve` 增加 `purpose` 参数，`submit` 允许省略 `sql` 并提交文字回答，系统提示解释各用途，`information_retrieved` 标记则确认目录确实被检索过。会话检索复用这四个部分。

#### 会话开关和数据库范围

在 `ToolContext` 中增加 `conversation_answers: bool = False`，由 `agent.py` 从流水线状态设置。语义存储和 SQL 都使用 `catalog_database` 解析数据库名称，因此 `ctx.database_name` 可用于指定要搜索的会话记忆，无需再传一套名称。下方英文原文保留了 `_database_id` 的代码示例。

该设计假设会话与结构化数据接入同一个目录数据库。方案撰写时，这一条件尚未处处成立，BEAM 数据使用 `beam_100K_2` 等独立名称。数据库没有语义层时，`search_semantic` 返回空结果，模型可继续尝试 SQL。

#### 检索用途

`retrieve` 原有 `sql` 和 `information` 两种 `purpose`。开启会话开关后增加 `conversation`，模型可在同一个问题中使用不同用途调用多次。`RETRIEVE_WITH_PURPOSE_TOOL` 依赖模块级 `PURPOSES` 常量，因此需按每次运行的开关构造工具结构，以便只在需要时提供第三个值。

#### 会话检索模块

新增 `react/conversation.py`，与 `react/information.py` 的结构一致。它接收 `ToolContext` 和查询词，调用 `search_semantic(query, database_name=ctx.database_name)`，并呈现找到的摘要和会话轮次。

输出预算需要兼顾其他数据。`max_observation_chars()` 为 8,000，而 BEAM 的读取器可接收 29,000 字符的会话内容。方案沿用 `information.py` 的两层展示，将最接近的少量结果完整返回，其余结果各占一行，参考 `_FULL_TERMS = 2`、`_term_block` 和 `_term_line`，为 SQL 所需表信息保留空间。

#### 三个回答条件

已有 `submit` 可在 `sql` 为空时接收文字 `response`。还需调整三个检查点。

1. `prompts.information_answers_offered()` 需要在会话搜索开启时允许文字回答，即使目录回答关闭也如此。
2. `loop._retrieve` 增加 `purpose == "conversation"` 分支，继续通过同一个检索工具分派。
3. `submit` 的无 SQL 回答检查增加 `conversation_retrieved` 标志，允许检索过目录或历史会话后的文字回答。英文原文保留了当时的拒绝消息。

系统提示也需要在会话开关开启时说明何时搜索历史会话。涉及过去说过、决定过、询问过或偏好过的内容时，可优先考虑会话。涉及数据当前内容的问题，继续使用相应的数据来源。

### 需要保持的约束

`purpose` 控制一个检索分派中的展示方式，为以后将会话和结构化数据合并到同一图谱保留空间。

BEAM 基准的原有测量路径保持不变。基准脚本 `run.py` 直接调用 `search_semantic` 并使用原始读取器提示，因此原文列出的 0.856、cognee 的 0.794 和 0.79 门槛具有可比性。通过智能体执行属于另一组实验，应单独测量。

### 实施顺序

1. 在 `ToolContext` 中增加 `conversation_answers` 和 `conversation_retrieved`，并由 `agent.py` 设置。
2. 实现带两层展示和输出预算的 `react/conversation.py`。
3. 按每次运行构造 `purpose` 枚举，并在 `_retrieve` 中增加分支。
4. 更新三个回答检查条件。
5. 加入系统提示。
6. 验证开关关闭时工具不出现、会话检索后标志正确、检索前拒绝无 SQL 回答、检索后允许回答，以及返回内容不超过预算。

## English

A plan, not a built thing. Nothing here is implemented yet.

## What this is for

Today the agent answers from two sources and chooses between them itself: it
writes SQL against the data, or it answers in words from the catalog. A third
source exists in the system and the agent cannot reach it — the semantic graph
built from past conversations, which `semanexus.retrieval.conversation`
searches and the BEAM benchmark scores.

The gap shows in questions that name no table. Asked *what did we decide about
the rate limit*, the answer is in a past conversation, the agent has no way to
look there, and it either writes a query against a table that does not hold the
answer or says it cannot find one.

The goal is that the agent decides, per question, whether to search past
conversations, search the catalog, or write SQL — and can do more than one of
them before it answers. Off by default, because most deployments have no
conversation memory and a tool offered without a source behind it is a
distraction the model pays for on every question.

## The shape it takes

This is the `information_answers` design a second time. That is deliberate:
there is already a working answer in the codebase to "let the agent answer in
words from somewhere other than the data", and a second mechanism that does the
same job differently is worse than a second use of the first one.

`information_answers` works like this today:

- a flag on `ToolContext`, set by the caller;
- when on, `retrieve` gains a `purpose` argument and `submit` makes `sql`
  optional, so prose can be the answer;
- the system prompt explains which questions call for which;
- a second flag, `information_retrieved`, records that the right view was
  actually consulted, so an SQL-less answer cannot be invented.

Conversations reuse all four.

### One flag, and no name to plumb

`ToolContext` gains `conversation_answers: bool = False`, next to
`information_answers`. `agent.py` sets it from pipeline state, the same line
and the same way.

A boolean is enough, and this is the part worth being explicit about. The
semantic store resolves a conversation memory through `catalog_database` — the
same table the SQL side resolves `database_name` against:

```python
def _database_id(database_name: str) -> str | None:
    rows = store().query_read(
        select(s.catalog_database.c.id).where(
            s.catalog_database.c.name == database_name
        )
    )
```

So `ctx.database_name` already names the memory to search. No second field, no
env var, nothing for the caller to keep in sync.

This assumes the conversations were ingested under the same catalog database as
the structured data. That is the end state being built towards and not yet true
everywhere — the BEAM runs ingest under their own name, `beam_100K_2`. Until
then the failure is benign rather than loud: `search_semantic` returns empty
hits when a database has no semantic layer instead of raising, so the tool
reports that it found nothing and the model moves on to SQL.

### `purpose` gains a third value

`retrieve` already takes `purpose`, today `sql` or `information`. It gains
`conversation` when the flag is on. The model picks per call and can call
`retrieve` twice with different purposes on one question, which is the whole
point: nobody knows in advance whether *what did we decide about the rate limit*
is a catalog question or a conversation one.

One wrinkle. `RETRIEVE_WITH_PURPOSE_TOOL` is a module-level constant built from
`PURPOSES`. A third value offered only sometimes means building the schema per
episode from the flags rather than once at import. Small, but it is a change in
kind and not a line.

### The new code is one module

`react/conversation.py`, sibling to `react/information.py` and the same shape:
search, then render what was found as itself.

```python
def conversation(ctx: ToolContext, query: str) -> str:
    """What past conversations hold on *query*, as an observation."""
```

It calls `search_semantic(query, database_name=ctx.database_name)` and renders
the note and the turns behind it.

The budget needs care. `max_observation_chars()` is 8,000 and conversation
turns are large — BEAM's own reader is given 29,000 characters of them. So this
needs the two-tier rendering `information.py` already uses for terms, where the
nearest couple of hits come back in full and the rest as one line each
(`_FULL_TERMS = 2`, `_term_block` against `_term_line`). A conversation search
that fills the window leaves no room for the tables a SQL answer still needs.

### Three gates are catalog-shaped and would block it

The answering machinery needs nothing new — `submit` already accepts an empty
`sql` with a prose `response`, and that *is* a conversation answer. But three
places currently say "catalog" where they mean "a source other than the data":

1. `prompts.information_answers_offered()` decides whether prose may be
   submitted at all. It has to be true when conversation search is on, even if
   catalog answers are off.
2. `loop._retrieve` dispatches on `purpose == "information"`. It needs the
   third branch, and it should stay one function rather than becoming a third
   tool (see below).
3. The guard in `submit` refuses an SQL-less answer unless
   `ctx.information_retrieved`:

   ```
   "Not accepted. An answer without SQL has to come from the catalog:
    retrieve what you will say first (purpose=information), or write a query."
   ```

   This needs a `conversation_retrieved` flag set the same way, and the guard
   widened to accept either. Missing this one is the subtle failure: the model
   searches conversations, finds the answer, and is then refused permission to
   say it.

### The prompt

`_INFORMATION_OPENING` frames a two-way choice, catalog or SQL. It needs a
third source and a rule for when a past conversation is the right one — roughly
that a question about what was said, decided, asked for or preferred is a
conversation question, where a question about what the data contains is not.
Added only when the flag is on, so a deployment without conversations reads the
prompt it reads today.

## What to keep straight

**`purpose` is a rendering choice over one dispatch, not three tools.** The
stated direction is that conversations and structured data become one graph.
When that happens a view is cheap to collapse into another view, and three
sibling tools are not. Keeping the branch inside `_retrieve` is what makes the
join cheap later.

**The benchmark number is unaffected, and should stay that way.** The BEAM
harness calls `search_semantic` directly from `run.py` with the original reader
prompt, byte-exact, and never goes through the agent. That is what makes 0.856
comparable to cognee's 0.794 against a bar of 0.79. Routing the benchmark
through the agent would be a different arm and a different number; the
one-shot path stays as the headline and anything agentic is measured beside it.

## Order of work

1. `conversation_answers` and `conversation_retrieved` on `ToolContext`, set in
   `agent.py`.
2. `react/conversation.py`, with the two-tier rendering and the budget.
3. The `purpose` enum built per episode; the `_retrieve` branch.
4. The three gates widened.
5. The prompt clause.
6. Tests: the tool is absent when the flag is off; a conversation search sets
   `conversation_retrieved`; a prose answer is refused before any search and
   accepted after one; the observation stays inside the budget.
