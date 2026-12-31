# 知识库问答 Agent

一个基于 **FastAPI + Qdrant + 本地 BGE Embedding + OpenAI 兼容大模型** 搭建的个人知识库问答应用。支持上传 PDF / Word / Markdown / TXT 文档，自动完成解析、切分、向量化和入库，并通过 Web 聊天界面进行带引用来源的 RAG 问答。

## 功能特性

- **文档上传入库**：浏览器拖拽或点击上传，支持 `.pdf`、`.docx`、`.md`、`.txt`，上传后自动解析、切分并写入向量数据库
- **语义检索**：基于本地 `BAAI/bge-small-zh-v1.5` Embedding 模型（512 维）进行向量相似度检索
- **带引用回答**：回答基于检索到的知识片段生成，并在末尾标注引用来源（文件名 + Chunk 编号）
- **问题处理**：自动清洗输入，拦截空问题与超长问题（>1000 字），支持 `qa` / `summary` 任务分类
- **知识库管理**：侧边栏展示已入库文档及各文档片段数，重复上传同名文件会覆盖旧索引
- **Web UI**：内置响应式聊天界面，无前端构建依赖，由 FastAPI 直接托管
- **OpenAI 兼容**：支持 DeepSeek 等 OpenAI 兼容协议的大模型服务

## 技术栈

| 模块 | 技术 |
| --- | --- |
| Web 框架 | FastAPI + Uvicorn |
| 前端 | 原生 HTML / CSS / JavaScript |
| 向量数据库 | Qdrant |
| Embedding | Sentence Transformers + `BAAI/bge-small-zh-v1.5` |
| 大语言模型 | OpenAI 兼容接口（默认配置 DeepSeek） |
| 文档解析 | pypdf、python-docx、Markdown、TXT |
| 依赖管理 | uv（Python 3.11+） |

## 项目结构

```text
knowledge_agent/
├── app/
│   ├── main.py            # FastAPI 入口：页面、上传、文档列表、问答接口
│   ├── document_loader.py # 文档解析与文本切分
│   ├── embedding.py       # 本地 BGE Embedding
│   ├── vector_store.py    # Qdrant 向量库读写与文档列表
│   ├── rag_chain.py       # 检索、Prompt 构建、带引用回答生成
│   └── static/
│       ├── index.html     # 聊天界面
│       ├── style.css      # 页面样式
│       └── app.js         # 前端交互逻辑
├── documents/             # 文档存放目录（含示例文档）
├── models/                # 本地 Embedding 模型（不提交到 Git）
├── .env.example           # 环境变量示例
├── Dockerfile             # 应用镜像构建文件
├── docker-compose.yml     # app + qdrant 一键编排
├── requirements-docker.txt
├── .gitignore
├── pyproject.toml
└── uv.lock
```

## 快速开始

### 方式一：Docker Compose 一键部署（推荐）

适合把项目交给别人直接运行，只需要本机安装好 Docker Desktop。

#### 1. 配置环境变量

复制示例文件并填写模型服务配置：

```bash
cp .env.example .env
```

Windows CMD：

```bat
copy .env.example .env
```

`.env` 内容示例（DeepSeek）：

```dotenv
OPENAI_API_KEY=你的 API Key
OPENAI_BASE_URL=https://api.deepseek.com
OPENAI_MODEL=deepseek-flash
```

任何兼容 OpenAI Chat Completions 协议的服务都可以通过修改这三个变量接入。

#### 2. 准备 Embedding 模型

将 `BAAI/bge-small-zh-v1.5` 模型放到 `models/bge-small-zh-v1.5` 目录。例如使用 ModelScope 下载：

```bash
pip install modelscope
modelscope download --model BAAI/bge-small-zh-v1.5 --local_dir models/bge-small-zh-v1.5
```

也可以从 Hugging Face 获取。如果本地没有该目录，容器启动时会尝试在线加载 `BAAI/bge-small-zh-v1.5`。

#### 3. 一键启动

```bash
docker compose up -d --build
```

启动后会同时运行两个容器：

- `app`：FastAPI 后端和 Web 前端，映射到本机 `8000` 端口
- `qdrant`：Qdrant 向量数据库，映射到本机 `6333` 端口，数据保存在 `qdrant_data` 卷中

启动完成后打开浏览器访问 <http://127.0.0.1:8000>，上传文档后即可提问。

#### 4. 停止与清理

```bash
docker compose down
```

如果需要连同 Qdrant 中的向量数据一起删除：

```bash
docker compose down -v
```

如果本机 `8000` 端口已被占用，可以通过环境变量修改映射端口，例如：

```bash
APP_PORT=8001 docker compose up -d --build
```

然后访问 <http://127.0.0.1:8001>。

### 方式二：本地运行（开发模式）

适合修改代码时调试，前端和 FastAPI 后端在本机运行，仅 Qdrant 使用 Docker 容器。

#### 1. 环境要求

- Python 3.11+
- [uv](https://docs.astral.sh/uv/)
- Docker（用于启动 Qdrant）

#### 2. 启动 Qdrant

```bash
docker run -d --name knowledge-qdrant -p 6333:6333 qdrant/qdrant
```

验证服务是否可用：

```bash
curl http://127.0.0.1:6333/collections
```

#### 3. 准备 Embedding 模型与 `.env`

参考方式一完成 Embedding 模型准备和 `.env` 配置。

#### 4. 安装依赖并启动

```bash
uv sync
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000
```

启动后打开浏览器访问 <http://127.0.0.1:8000>。

## 使用说明

1. 在左侧「文档入库」区域点击或拖拽上传文档，等待提示「已入库」
2. 左侧「知识库文档」列表会显示已入库文档及片段数量
3. 在右侧输入问题并发送，系统会检索相关片段并生成带引用来源的回答
4. 点击「新对话」可清空当前聊天记录

## API 说明

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/` | 聊天界面页面 |
| GET | `/health` | 服务与 Qdrant 连接状态 |
| GET | `/documents` | 已入库文档列表及片段数 |
| POST | `/upload` | 上传文档并自动解析入库 |
| POST | `/chat` | 知识库问答，返回答案与引用 |

### 上传文档

```bash
curl -X POST "http://127.0.0.1:8000/upload" -F "file=@documents/agent.txt"
```

返回示例：

```json
{
  "status": "success",
  "file_name": "e3b0c442-xxxx.txt",
  "original_name": "agent.txt",
  "chunk_count": 3
}
```

### 知识库问答

```bash
curl -X POST "http://127.0.0.1:8000/chat" \
  -H "Content-Type: application/json" \
  -d "{\"question\":\"自主智能体如何完成任务规划？\",\"session_id\":\"session_001\"}"
```

返回示例：

```json
{
  "status": "success",
  "task_type": "qa",
  "answer": "自主智能体通过规划模块拆解目标……\n\n引用信息：\n[1] agent.pdf Chunk-0",
  "references": ["[1] agent.pdf Chunk-0"]
}
```

## 工作流程

```mermaid
flowchart LR
    A[上传文档] --> B[文档解析]
    B --> C[文本切分<br/>chunk_size=200, overlap=50]
    C --> D[本地 BGE Embedding]
    D --> E[(Qdrant<br/>personal_knowledge)]
    F[用户提问] --> G[问题清洗与分类]
    G --> H[问题向量化]
    H --> I[语义检索 Top-K]
    E --> I
    I --> J[构建带来源 Prompt]
    J --> K[大语言模型生成]
    K --> L[附加引用信息返回]
```

## 自定义配置

- **切分参数**：修改 `app/document_loader.py` 中 `split_text(text, chunk_size=200, overlap=50)`
- **检索数量**：修改 `app/rag_chain.py` 中 `retrieve_docs(question, top_k=3)`
- **最大问题长度**：修改 `app/main.py` 中 `MAX_QUESTION_LENGTH = 1000`
- **集合名称 / 向量维度**：修改 `app/vector_store.py` 中 `COLLECTION_NAME`；若更换 Embedding 模型导致维度变化，需要删除 Qdrant 中旧集合并重新上传文档

## 说明

- 默认使用本地 `BAAI/bge-small-zh-v1.5` 生成 512 维向量，因此无需调用云端 Embedding 接口
- 若使用 DeepSeek 作为生成模型，请确认其 OpenAI 兼容接口地址与模型名
- 请勿将 `.env`、`models/` 等本地文件提交到仓库（已在 `.gitignore` 中忽略）
