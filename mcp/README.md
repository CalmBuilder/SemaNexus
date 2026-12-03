<!--
@Time    : 2026/12/02 11:44
@Author  : zhanglp8181
@File    : README.md
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
-->

# SemaNexus MCP

[中文](#中文使用说明) · [English](#install-and-run)

## 中文使用说明

MCP 服务让支持 MCP 的智能体使用自然语言提问，并读取回答背后的语义层。服务只通过 SemaNexus 公开 API 工作，不持有数据库凭据；每位用户使用自己的账号登录，访问范围由其权限决定。工具只读，不会修改术语、数据目录或源数据库。

在项目根目录运行以下命令。

```sh
SEMANEXUS_API_URL=http://localhost:3000 uvx --from ./mcp semanexus-mcp
```

MCP 默认使用简体中文；需要英文时设置 `SEMANEXUS_MCP_LOCALE=en`。语言按 MCP 服务进程配置，与网页语言切换相互独立；修改环境变量后需重启 MCP 服务。原有的命令、配置项、工具名和参数继续有效。将 MCP 客户端连接到 `http://localhost:3003/mcp`，修改客户端配置后重新启动，并按提示登录。生产环境应将地址替换为客户端可访问的服务地址。详细配置、工具列表和排错步骤见 [MCP 中文指南](../docs/mcp.md#中文使用指南)。

An [MCP](https://modelcontextprotocol.io) server for
SemaNexus. It lets any
MCP-capable agent — Cursor, Claude Desktop, an internal agent — ask questions in
natural language about the data a SemaNexus deployment is connected to, and inspect the
semantic layer behind the answers.

## Install and run

MCP 默认使用简体中文。设置 `SEMANEXUS_MCP_LOCALE=en` 可切换为英文。

The MCP server defaults to Simplified Chinese. Set `SEMANEXUS_MCP_LOCALE=en` to use English.
This setting applies to the MCP server process, independently of the web UI's
language switch; restart the MCP server after changing it.

From the repository root, use `uvx` to build and run the MCP server:

```sh
uvx --from ./mcp semanexus-mcp
```

From a checkout of this directory, `uvx --from . semanexus-mcp` does the same.

Run one server; people log in through it. The URL of your SemaNexus deployment is the
only thing it needs to be told:

```sh
SEMANEXUS_API_URL=https://semanexus.example.com semanexus-mcp
```

## Connect a client

In Cursor (`~/.cursor/mcp.json`) or Claude Desktop
(`claude_desktop_config.json`), point at the URL. There are no credentials in the
config:

```json
{
  "mcpServers": {
    "semanexus-mcp": {
      "url": "https://semanexus-mcp.example/mcp"
    }
  }
}
```

The client offers to sign in, the user gets SemaNexus's normal login page, and every
call afterwards runs as that person.

Then ask something like *"what does SemaNexus mean by an active customer, and how many
were there last quarter?"*

## Tools

`ask_question` is the one that answers questions: it runs SemaNexus's text-to-SQL agent
and returns the answer, the SQL it ran, and the rows. The rest — `search_terms`,
`describe_table`, `check_answerable` and friends — let an agent learn the
vocabulary and check its assumptions first.

Every tool reads, and every tool works through the semantic layer: there is none
for browsing databases, schemas, or raw columns. Nothing here modifies the
glossary, the catalog, or the underlying databases.

## Notes

This server is a plain HTTP client of the SemaNexus API, so it needs no database
credentials and can run anywhere that can reach your deployment. It holds no
credentials of its own either — SemaNexus signs each caller in — so it never has more
access than the person calling it.

Full documentation — all configuration variables, the complete tool list, and how
to extend it — is in [`docs/mcp.md`](../docs/mcp.md).
