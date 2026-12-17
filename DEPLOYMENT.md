<!--
@Time    : 2026/12/02 11:44
@Author  : zhanglp8181
@File    : DEPLOYMENT.md
@Software: PyCharm
SPDX-License-Identifier: Apache-2.0
-->

# Deploying SemaNexus on Kubernetes

[中文](#中文部署说明) · [English](#released-artifacts)

## 中文部署说明

本仓库的 Helm Chart 位于 `helm/semanexus`。部署前请先构建本仓库镜像，将其放到 Kubernetes 集群可访问的镜像仓库，并在本地 Chart 中填写镜像地址和版本。

1. 在项目根目录构建后端和前端镜像。以下命令使用本机架构；发布和镜像仓库登录选项可通过 `make help` 查看。

   ```bash
   make build TAG=0.2.7
   ```

   将构建的后端镜像和前端镜像推送到集群可以拉取的仓库。数据接入服务与后端使用同一镜像。

2. 用编辑器创建仅自己可读取的配置文件，例如 `semanexus-values.yaml`。请将地址、版本和密码替换成实际值，并将此配置存放在仓库外。可在界面添加数据连接，也可填写 `connectionStrings`。将 `appUrl` 设为用户实际访问的完整源地址。

   ```yaml
   defaultModelsApiKey: "替换为模型服务密钥"
   postgresPassword: "替换为数据库密码"
   adminEmail: "替换为管理员邮箱"
   adminPassword: "替换为管理员密码"
   appUrl: "http://localhost:3000"
   backend:
     image:
       repository: "registry.example.com/your-team/semanexus/server"
       tag: "your-version"
   ingestion:
     image:
       repository: "registry.example.com/your-team/semanexus/server"
       tag: "your-version"
   frontend:
     image:
       repository: "registry.example.com/your-team/semanexus/web"
       tag: "your-version"
   ```

   ```bash
   chmod 600 semanexus-values.yaml
   ```

3. 安装本地 Chart 并查看安装状态。

   ```bash
   helm install semanexus ./helm/semanexus -f semanexus-values.yaml
   helm list
   ```

   升级已有实例前，请保留原 release 名称、数据库用户名和数据库名。读取现有 PostgreSQL StatefulSet 的 `app.kubernetes.io/name` 选择器，并在 values 文件中设置相同的 `nameOverride`；如果旧前端仍使用旧后端 Service 地址，先将该名称填入 `backend.compatibilityServiceName`，待前端完成切换后再移除。使用 Vault 的旧实例需在升级前显式设置原有 `vaultKvMount` 和 `vaultAuthMount`（本地部署对应 `VAULT_KV_MOUNT` 和 `VAULT_AUTH_MOUNT`）；新环境默认分别为 `semanexus` 和 `approle`，改动挂载路径不会迁移已有密钥；确实完成迁移后才能设置 `vaultAllowMountChange=true`。Chart 会检查已存在的 PostgreSQL 选择器和托管 Secret 中的数据库身份，发现不一致时停止。

   已部署的实例使用原 release 名称执行 `helm upgrade`。管理员邮箱和密码是必填项，安装时会创建首位管理员。完整选项见 [values.yaml](./helm/semanexus/values.yaml)。Chart 还会运行后端 Alembic 迁移和前端 Prisma 结构同步。升级旧数据库前应备份并检查数据；若旧版 `frontend.conversation_analytics` 表缺少 `user_id` 列，前端脚本会清空该表的旧统计记录，不会因此清空会话表。如需本机端口转发，可运行以下命令。

   ```bash
   kubectl port-forward svc/frontend 3000:3000
   ```

前端和 pgAdmin 的服务默认使用集群内地址。直接在本机使用时，按前文的端口转发命令访问。需要通过节点 IP 访问时，可设置 `frontend.service.type=NodePort`，并把 `appUrl` 设置成浏览器实际访问的完整地址。

然后打开 <http://localhost:3000>。如果使用远程域名、镜像拉取凭据或独立身份服务，请同时按实际环境设置相关 Chart 选项。

## English deployment guide

Build the backend and frontend images from this checkout, then place them in a
registry accessible to the cluster. The ingestion service uses the backend
image. For a local build with the chart's default image tag:

```bash
make build TAG=0.2.7
```

Create a private values file as shown above, setting `appUrl`, the administrator
credentials, database password, model configuration, and all three image
repositories and tags. Keep the file outside Git and restrict its permissions.
Then install the local chart:

```bash
helm install semanexus ./helm/semanexus -f semanexus-values.yaml
kubectl port-forward svc/frontend 3000:3000
```

Use the existing release name when upgrading. Inspect and back up existing data
first. The Helm frontend migration clears old `frontend.conversation_analytics`
rows if the old table lacks `user_id`; Compose instead stops if it cannot add
the column without data loss. Neither policy clears conversation tables.
