<!--
@Time    : 2026/12/02 11:44
@Author  : zhanglp8181
@File    : conversation-api.md
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
-->

# 会话 API / Conversation API

[中文](#中文) · [English](#english)

## 中文

客户端通过经过身份验证的 Next.js 网关调用 `POST /api/chat/completions`。请求使用会话 Cookie 或 API 令牌认证，具体方式见[身份验证](./authentication.md)。请求和响应结构记录在 [OpenAPI 规范](./openapi/semanexus-api.json)中。

### 响应流

响应采用服务器发送事件（SSE）。每个事件的 `data:` 行包含一个 JSON 对象，最后以纯文本 `data: [DONE]` 结束。

| `type` | 内容 |
| --- | --- |
| `step` | 智能体步骤开始或结束时的进度，包括 `node`、`phase` 和结束时的 `thought`。 |
| `sql` | 已通过验证、即将执行的查询。 |
| `result` | 最终 `answer`，包括文字 `response`、`sql_code`、结果行 `sql_response_from_db` 和步骤记录 `thoughts`。 |
| `charts` | 查询结果的图表或表格，包含 `content` 和 `sql_response`。查询成功执行且请求带有 `conversation_id` 时，在 `result` 之后发送。 |
| `error` | 说明运行失败原因的 `message`。 |

一次请求可能连续调用模型多次，通常需要几十秒。可以像下方英文示例一样逐行读取流，在收到 `[DONE]` 时结束。

请求可选传入 `locale`，值为 `zh-CN` 或 `en`，用于指定回答语言。省略时沿用原有默认行为。MCP 的 `ask_question` 对同一调用进行封装，并以独立字段返回回答、SQL 和结果行。更多内容见 [MCP 文档](./mcp.md)。

### 会话

`conversation_id` 是可选字段。

回答引用历史会话时，`citations` 可返回已核对的引用情况，包括 `cited`、`read`、`noted`、`unread` 和 `unseen`。这些字段记录智能体实际看到的内容范围，不含原始会话正文。

- 不传时执行无状态的单次请求。
- 传入客户端生成的 UUID 以创建或继续会话，同一会话的后续轮次复用该值。
- 收到 `[DONE]` 后再发送下一轮。同一会话同时发起另一请求会返回 `409 Conversation in progress`。

```json
{
  "question": "What about last month?",
  "conversation_id": "d61d8aa3-d496-4fa7-97ce-4f831c162e7f",
  "locale": "zh-CN"
}
```

处理会话中的新一轮问题时，后端最多读取最近五轮已完成的对话，总长度不超过 12,000 字符。它会先把依赖上下文的追问改写为独立问题，再运行自然语言转 SQL 智能体。独立问题保持原样。改写只使用之前的问题、回答和 SQL，智能体思考过程、图表数据、错误及原始结果行不会参与。

历史记录归当前认证用户所有。通过 API 创建的会话可由其所有者在 `/chat?focus=<conversation_id>` 打开。网页界面自行管理会话 ID。

### 信任边界

调用方应通过 Next.js 网关（APP_URL，Compose 默认端口 3000）访问 API。网关确认用户身份，后端验证由共享密钥生成的服务凭据。仅传入 x-semanexus-user-id 无法直接调用内部业务接口。带有 conversation_id 的请求需要已认证的用户身份。

## English

Clients ask questions through the authenticated Next.js gateway:

```text
POST /api/chat/completions
```

Authenticate with a session cookie or an API token (see
[authentication.md](./authentication.md)). The request and response schemas are
in [`openapi/semanexus-api.json`](./openapi/semanexus-api.json).

## Response stream

The response is a server-sent event stream. Each event's `data:` line holds one
JSON object, and the stream ends with `data: [DONE]`, a final line that isn't
JSON.

| `type`   | Carries |
| -------- | ------- |
| `step`   | An agent step starting or ending (`node`, `phase`, and `thought` on end), for showing progress. |
| `sql`    | A query that passed validation and is about to run. |
| `result` | The final `answer`: `response` (prose), `sql_code`, `sql_response_from_db` (rows), `thoughts` (step trace), and optional `citations` (`cited`, `read`, `noted`, `unread`, `unseen` receipts when the accepted answer cited past conversations). |
| `charts` | A chart or table for the result (`content`, `sql_response`). Sent after `result` when the query ran and the request includes a `conversation_id`. |
| `error`  | A `message` describing why the run failed. |

A run makes many sequential model calls and typically takes tens of seconds, so
read the stream as it arrives:

```python
import json
import os

import requests

response = requests.post(
    "https://semanexus.example.com/api/chat/completions",
    headers={"x-api-key": os.environ["SEMANEXUS_API_TOKEN"]},
    json={"question": "How many orders shipped last week?"},
    stream=True,
    timeout=900,
)
response.raise_for_status()

for line in response.iter_lines(decode_unicode=True):
    if not line or not line.startswith("data:"):
        continue
    payload = line.removeprefix("data:").strip()
    if payload == "[DONE]":
        break
    event = json.loads(payload)
    if event["type"] == "step":
        print("…", event.get("node"), event.get("phase"))
    elif event["type"] == "result":
        answer = event["answer"]
        print(answer["response"])
        print(answer["sql_code"])
    elif event["type"] == "error":
        raise RuntimeError(event["message"])
```

The MCP server's `ask_question` tool wraps this same call and returns the
answer, SQL, and rows as separate fields; see [mcp.md](./mcp.md).

## Conversations

The optional `locale` field accepts `zh-CN` or `en` to set the answer language.
Omitting it preserves the existing default behavior.

`conversation_id` is optional:

- Omit it for a stateless, one-shot request.
- Send a client-generated UUID to start or continue a conversation, and reuse it
  for every turn in the thread.
- Wait for `[DONE]` before sending the next turn. An overlapping request on the
  same conversation returns `409 Conversation in progress`.

```json
{
  "question": "What about last month?",
  "conversation_id": "d61d8aa3-d496-4fa7-97ce-4f831c162e7f"
}
```

For a conversational turn, the backend loads up to the five most recent
completed turns (capped at 12,000 characters) and rewrites a contextual
follow-up such as "What about August?" into a standalone question before
running the text-to-SQL agent. Independent questions pass through unchanged.
Only prior questions, answers, and SQL feed that rewrite; agent thoughts, chart
payloads, errors, and raw result rows stay out of it.

Conversation history belongs to the authenticated user. An API-created
conversation opens in the UI at `/chat?focus=<conversation_id>` for the user who
owns it. The web UI manages its own conversation IDs.

## Trust boundary

Call the Next.js gateway (APP_URL, port 3000 in Compose). It authenticates the user.
The backend verifies a service credential derived from the shared AUTH_SECRET.
The user ID header alone cannot authorize direct calls. Requests with
a conversation_id require an authenticated user. Keep internal ports private.
