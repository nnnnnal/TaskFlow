# TaskFlow

**基于 FastAPI 的任务管理系统后端**

TaskFlow 是一个基于 Python 和 FastAPI 构建的任务管理系统后端项目，采用分层架构，集成 MySQL、Redis、JWT 身份认证、乐观锁、数据库迁移和 Docker 容器化部署。

项目重点实践后端开发中的用户身份认证、资源权限隔离、缓存管理、并发控制、异常处理及自动化测试。

## 1. 技术栈

| 技术 | 用途 |
|---|---|
| Python 3.14 | 后端开发语言 |
| FastAPI | Web API 框架 |
| SQLAlchemy | ORM 与数据库交互 |
| MySQL 8.4 | 关系型数据库 |
| PyMySQL | MySQL 驱动 |
| Redis 8 | 缓存 |
| Pydantic | 请求参数与数据校验 |
| JWT | 用户身份认证 |
| Argon2 | 用户密码哈希 |
| Alembic | 数据库版本迁移 |
| Pytest | 自动化测试 |
| Docker Compose | 容器化部署 |

## 2. 核心功能

### 2.1 用户认证与授权

- 用户注册与登录。
- 使用 Argon2 对用户密码进行哈希处理。
- 使用 JWT 实现无状态身份认证。
- 基于 FastAPI Depends 实现当前用户依赖注入。
- 实现用户级资源权限隔离，防止跨用户访问和修改任务。

### 2.2 任务管理

- 任务创建、查询、修改和删除（CRUD）。
- 支持任务状态管理。
- 支持分页、条件筛选和排序。
- 使用 Pydantic 进行请求数据校验。
- 统一处理业务异常。

### 2.3 Redis 缓存

- 实现任务列表缓存与任务详情缓存。
- 使用用户 ID 构建缓存键，实现用户级缓存隔离。
- 支持空值缓存，降低缓存穿透风险。
- 数据更新后主动失效相关缓存。
- Redis 不可用时自动回退至 MySQL，保证 API 基本可用性。

### 2.4 并发控制

采用 SQLAlchemy 乐观锁机制实现任务更新的并发控制。

- 使用 `version_id_col` 管理数据版本。
- 更新请求携带 `expected_version`。
- 检测数据版本冲突，避免并发更新覆盖。
- 保证更新操作的数据一致性。

### 2.5 数据库迁移

使用 Alembic 管理数据库结构变更：

- 建立初始数据库结构。
- 通过迁移增加乐观锁版本字段。
- 管理任务标题索引。
- 支持数据库版本查询和升级。
- Docker 启动时自动执行数据库迁移。

## 3. 系统架构

```mermaid
flowchart TB
    A[Client / HTTP Request]
    B[FastAPI]
    C[Authentication & Dependencies]
    D[Routers]
    E[Service Layer]
    F[SQLAlchemy ORM]
    G[(MySQL)]
    H[(Redis)]
    I[Alembic]

    A --> B
    B --> C
    B --> D
    C --> D
    D --> E
    E --> F
    F --> G
    E <--> H
    I -. Schema Migration .-> G
```

采用分层设计：

- **Routers**：处理 HTTP 请求、响应和接口级异常。
- **Dependencies**：处理数据库会话与用户身份认证。
- **Services**：封装任务和用户相关业务逻辑。
- **Models**：定义 SQLAlchemy ORM 数据模型。
- **Schemas**：定义请求和响应的数据结构。
- **Redis**：提供缓存服务。
- **Alembic**：负责数据库 Schema 版本管理。

## 4. 项目结构

```text
taskflow/
├── alembic/                 # 数据库迁移文件
│   └── versions/
├── docker/                  # Docker 初始化脚本
│   └── mysql/
│       └── init/
├── routers/                 # API 路由
│   ├── auth.py
│   └── tasks.py
├── services/                # 业务逻辑层
│   ├── task_service.py
│   └── user_service.py
├── tests/                   # 自动化测试
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_cache.py
│   ├── test_permissions.py
│   ├── test_resilience.py
│   ├── test_smoke.py
│   └── test_tasks.py
├── dependencies.py          # 依赖注入与身份认证
├── database.py              # 数据库连接
├── models.py                # ORM 数据模型
├── schemas.py               # Pydantic 数据模型
├── security.py              # JWT 与密码安全
├── redis_client.py           # Redis 客户端
├── main.py                  # FastAPI 应用入口
├── alembic.ini              # Alembic 配置
├── requirements.txt         # 项目依赖
├── requirements-dev.txt     # 开发测试依赖
├── Dockerfile
├── compose.yaml
├── .env.example
└── README.md
```

## 5. 环境配置

### 5.1 基础环境

- Python 3.14
- MySQL 8.4
- Redis 8
- Docker
- Docker Compose

### 5.2 配置环境变量

复制环境变量模板：

```bash
cp .env.example .env
```

根据本地环境修改 `.env` 中的数据库连接、Redis 配置和 JWT 密钥。

注意：`.env` 包含敏感配置，不应提交到 Git 仓库。

## 6. 本地开发运行

### 6.1 创建虚拟环境

```bash
python -m venv .venv

source .venv/bin/activate
```

### 6.2 安装依赖

```bash
pip install -r requirements-dev.txt
```

### 6.3 执行数据库迁移

确保 MySQL 和 Redis 已启动，并且数据库及用户已经创建。

```bash
alembic upgrade head
```

### 6.4 启动服务

```bash
uvicorn main:app --reload
```

服务启动后访问：

- API 地址：http://127.0.0.1:8000/
- Swagger 文档：http://127.0.0.1:8000/docs

## 7. Docker 部署

项目使用 Docker Compose 管理 MySQL、Redis、数据库迁移任务和 FastAPI 服务。

### 7.1 构建并启动

```bash
docker compose up -d --build
```

启动流程：

1. Compose 启动 MySQL，并等待健康检查通过。
2. Redis 独立启动，同时 db-init 等待 MySQL 就绪。
3. db-init 执行 `alembic upgrade head`，完成数据库迁移。
4. FastAPI 等待 db-init 成功退出且 Redis 健康检查通过后启动。

### 7.2 查看容器状态

```bash
docker compose ps -a
```

### 7.3 查看应用日志

```bash
docker compose logs -f app
```

### 7.4 停止服务

```bash
docker compose down
```

## 8. 数据库迁移

查看迁移历史：

```bash
alembic history
```

查看当前数据库版本：

```bash
alembic current
```

生成新的迁移文件：

```bash
alembic revision -m "migration description"
```

执行迁移：

```bash
alembic upgrade head
```

数据库结构由 Alembic 统一管理，不依赖应用启动时的 `create_all()` 自动创建或修改已有表结构。

## 9. API 接口

### 用户认证

| Method | Endpoint | Description |
|---|---|---|
| POST | `/auth/register` | 用户注册 |
| POST | `/auth/login` | 用户登录 |
| GET | `/auth/me` | 获取当前用户信息 |

### 任务管理

| Method | Endpoint | Description |
|---|---|---|
| GET | `/tasks` | 获取任务列表 |
| GET | `/tasks/{task_id}` | 获取任务详情 |
| POST | `/tasks` | 创建任务 |
| PATCH | `/tasks/{task_id}` | 局部更新任务 |
| PUT | `/tasks/{task_id}` | 完整更新任务 |
| DELETE | `/tasks/{task_id}` | 删除任务 |

受保护接口需要在 HTTP Header 中携带 Bearer Token：

```http
Authorization: Bearer <access_token>
```

具体请求参数、响应结构和错误码以 Swagger 文档为准。

## 10. 自动化测试

使用 Pytest 对项目核心功能进行自动化测试。

运行全部测试：

```bash
pytest -v
```

测试覆盖：

| 测试模块 | 测试内容 |
|---|---|
| test_auth.py | 注册、登录、JWT 验证、并发注册 |
| test_cache.py | 缓存命中、空值缓存、缓存失效 |
| test_permissions.py | 跨用户资源访问隔离 |
| test_resilience.py | Redis 故障降级 |
| test_smoke.py | API 基础可用性、测试数据库隔离 |
| test_tasks.py | CRUD、分页、参数校验、乐观锁 |

当前测试结果：

**20 passed**

## 11. 项目实践总结

通过 TaskFlow 项目，完成了以下后端开发实践：

1. 基于 FastAPI 构建分层 Web API。
2. 使用 SQLAlchemy 实现 ORM 数据访问。
3. 基于 JWT 和 Argon2 实现用户认证。
4. 实现多用户资源隔离。
5. 使用 Redis 实现缓存及缓存失效策略。
6. 实现 Redis 故障降级。
7. 使用乐观锁解决并发更新的数据一致性问题。
8. 使用 Alembic 管理数据库 Schema 迁移。
9. 使用 Pytest 实现自动化测试。
10. 使用 Docker Compose 完成多服务容器化部署。

---

**Project: TaskFlow**
**Version: 1.0.0**
