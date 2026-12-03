<!--
@Time    : 2026/12/02 11:44
@Author  : zhanglp8181
@File    : README.md
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
-->

# SemaNexus Web

[中文](#中文) · [English](#english)

## 中文

本目录是基于 [Next.js](https://nextjs.org) 的网页前端。数据页面和其他需要 API 的功能依赖项目根目录下的 Python 后端。完整配置见[项目说明](../README.md)。

完整标志来自[原始 Logo](../docs/assets/SemaNexus语义层引擎标志.webp)。[品牌资源](./public/brand/)包含网页副本、小尺寸标志和探索加载图。更新小尺寸 PNG 时同步更新 [MCP 的副本](../mcp/semanexus_mcp/semanexus-icon.png)。

在本目录安装依赖并启动开发服务器。

```bash
pnpm install
pnpm dev
```

开发命令会同步 Prisma 数据库结构并启动 3000 端口的前端。后端需要在另一个终端中从项目根目录启动。

```bash
uv run uvicorn semanexus.server.__main__:create_app --factory --reload --host 127.0.0.1 --port 3001
```

打开 `http://localhost:3000`。编辑 `app/page.tsx` 等页面文件后，开发服务器会自动更新页面。界面默认中文，可在右上角切换 English。项目使用 `next/font` 加载 Geist 字体。

有关 Next.js 的更多内容，请参阅 [Next.js 文档](https://nextjs.org/docs)、[交互式教程](https://nextjs.org/learn)和 [Next.js 代码仓库](https://github.com/vercel/next.js)。

## English

This is a [Next.js](https://nextjs.org) app. The Python API in `semanexus/` must also be running for `/data` and other API-backed routes. See the [root README](../README.md) for full setup.

From `frontend/`, install dependencies and start the development server:

```bash
pnpm install
pnpm dev
```

This synchronizes the Prisma database schema and starts Next.js on port **3000**. Start the FastAPI backend separately from the repository root:

```bash
uv run uvicorn semanexus.server.__main__:create_app --factory --reload --host 127.0.0.1 --port 3001
```

Open **http://localhost:3000**. You can edit `app/page.tsx` and other pages while the development server reloads them. The interface defaults to Chinese and the language selector also offers English. The project uses [`next/font`](https://nextjs.org/docs/app/building-your-application/optimizing/fonts) to load Geist.

See the [Next.js documentation](https://nextjs.org/docs), [interactive tutorial](https://nextjs.org/learn), and [Next.js repository](https://github.com/vercel/next.js) for more information.
