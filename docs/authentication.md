<!--
@Time    : 2026/12/02 11:44
@Author  : zhanglp8181
@File    : authentication.md
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
-->

# 身份认证、单点登录与 API 令牌

[中文](#中文) · [English](#authentication-sso-and-api-tokens)

## 中文

SemaNexus 使用 [Better Auth](https://github.com/better-auth/better-auth) 认证，并根据调用者的角色检查每次请求的权限。系统不开放自助注册；第一个账号由 `SEMANEXUS_ADMIN_EMAIL` 和 `SEMANEXUS_ADMIN_PASSWORD` 创建，Helm 对应的配置项为 `adminEmail` 和 `adminPassword`。

所有 `/api/...` 路由都通过 [`frontend/auth/resolve-user.ts`](../frontend/auth/resolve-user.ts) 按以下顺序识别调用者。

1. 浏览器会话 Cookie。
2. SemaNexus API 令牌，使用 `x-api-key` 或 `Authorization: Bearer`。
3. SemaNexus 向 MCP 客户端签发的 OAuth Bearer 令牌。

从 v0.3.3 起，企业 SSO 的 ID 令牌不能直接调用 API。自动化脚本请使用 SemaNexus API 令牌，MCP 客户端使用 OAuth 登录。浏览器仍可使用企业单点登录。

### 单点登录

在「设置 → 单点登录」中配置 SSO，并在身份提供方登记下列回调地址。

```text
<APP_URL>/api/auth/sso/callback
```

### API 令牌

浏览器使用会话 Cookie；脚本、笔记本和定时任务可以使用 API 令牌。

1. 打开右上角用户菜单，选择「API 令牌 → 新建令牌」。
2. 填写名称，可选择到期时间，默认永不过期，然后复制令牌。系统只保存令牌的 SHA-256 哈希，因此令牌只展示一次；丢失后需要重新创建。

调用任意 `/api/...` 接口时，可通过 `x-api-key` 或 `Authorization: Bearer <token>` 发送令牌。

```sh
curl -H "x-api-key: $SEMANEXUS_API_TOKEN" https://semanexus.example.com/api/terms
```

```python
import os
import requests

session = requests.Session()
session.headers["x-api-key"] = os.environ["SEMANEXUS_API_TOKEN"]
terms = session.get("https://semanexus.example.com/api/terms").json()
```

流式问答接口见 [conversation-api.md](./conversation-api.md)。

- **权限跟随所有者。**令牌本身没有独立权限，每次调用都按所有者当前角色授权，与浏览器中的权限一致。例如，只读用户的令牌只能执行该用户有权执行的操作。
- **可用于需要认证的路由。**[OpenAPI 规范](./openapi/semanexus-api.json)中需要认证的操作均可使用令牌。
- **撤销立即生效。**删除令牌，或删除、禁用其所有者后，下一次请求返回 401。
- **令牌不能管理令牌。**创建和撤销令牌需要已登录的会话，因此泄露的令牌不能自行创建后续令牌。

# Authentication, SSO, and API tokens

SemaNexus authenticates through [Better Auth](https://github.com/better-auth/better-auth)
and authorizes every call against the caller's role. Self-service sign-up is
disabled: the first account is the bootstrap admin from
`SEMANEXUS_ADMIN_EMAIL` / `SEMANEXUS_ADMIN_PASSWORD` (Helm: `adminEmail` /
`adminPassword`).

Every `/api/...` route resolves the caller in one place,
[`frontend/auth/resolve-user.ts`](../frontend/auth/resolve-user.ts), in this
order:

1. Browser session cookie
2. SemaNexus API token (`x-api-key`, or `Authorization: Bearer`)
3. OAuth bearer issued by SemaNexus to an MCP client

Starting in v0.3.3, an external SSO ID token cannot authenticate API requests. Use a SemaNexus API token for scripts or sign in through OAuth for MCP. Browser SSO remains available.

## SSO

Configure SSO under **Settings → Single Sign-On**. Register this redirect URI
with the identity provider:

```text
<APP_URL>/api/auth/sso/callback
```

## API tokens

A browser gets a session cookie; scripts, notebooks, and scheduled jobs use an
API token instead.

1. Open the user menu (top right) → **API Tokens** → **New token**.
2. Name it, optionally set an expiry (default: never), and copy the token.
   SemaNexus stores only a SHA-256 hash, so the token is shown once. If you
   lose it, mint a new one.

Send it as `x-api-key` (or `Authorization: Bearer <token>`) on any `/api/...`
call:

```sh
curl -H "x-api-key: $SEMANEXUS_API_TOKEN" https://semanexus.example.com/api/terms
```

```python
import os
import requests

session = requests.Session()
session.headers["x-api-key"] = os.environ["SEMANEXUS_API_TOKEN"]
terms = session.get("https://semanexus.example.com/api/terms").json()
```

For the streaming question API, see
[conversation-api.md](./conversation-api.md).

How tokens behave:

- **A token acts as its owner.** It has no permissions of its own; each call is
  authorized against the owner's role, as in the browser. A viewer's token can
  do what a viewer can.
- **Every authenticated route accepts it.** Any operation in
  [`openapi/semanexus-api.json`](./openapi/semanexus-api.json) that
  requires authentication works with a token.
- **Revocation is immediate.** Delete the token, or delete or ban its owner,
  and the next request returns 401.
- **Tokens cannot manage tokens.** Creating and revoking tokens requires a
  signed-in session, so a leaked token cannot mint its own successors.
