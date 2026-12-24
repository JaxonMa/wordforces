# Wordforces

个性化背单词系统：Codeforces 风格 Rating 与十段位、定级赛、巅峰赛 / 万强赛、记忆曲线练习、影子对决，以及可选的本地大模型功能。

词库：四级、六级、雅思、托福（`data/raw/*.jsonl`），12895 个单词带 800–3500 难度 Rating（`data/ratings.json`）。

## 启动

需要 Python 3.11+ 与 Node.js 20.19+。

后端（http://127.0.0.1:8000 ，接口文档在 `/docs`）：

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env      # 修改 JWT_SECRET
.venv/bin/uvicorn app.main:app --port 8000
```

前端（http://localhost:5173 ，开发服务器把 `/api`、`/static` 代理到 8000 端口）：

```bash
cd frontend
npm install
npm run dev
```

## 演示账号

影子对决需要 25–35 天前的作答记录。以下命令创建带 30 天前记录的账号 `demo` / `demo123456`：

```bash
cd backend
.venv/bin/python -m scripts.demo_data create
```

正式上线前执行 `.venv/bin/python -m scripts.demo_data delete`，并删除 `backend/scripts/` 与 `tests/test_api_smoke.py` 中依赖它的用例。

## 本地 AI（默认关闭）

在 `backend/.env` 中设置 `AI_ENABLED=true` 后重启后端。

| 功能 | 依赖 | 配置 |
|---|---|---|
| 水平诊断、单词助记、语境填空 | OpenAI 兼容接口（Ollama、LM Studio） | `LLM_BASE_URL`、`LLM_MODEL`、`LLM_TIMEOUT_SECONDS` |
| 记忆配图 | Stable Diffusion WebUI（`--api`） | `IMAGE_GEN_BASE_URL`、`IMAGE_GEN_TIMEOUT_SECONDS` |

服务关闭或不可用时接口返回 `503 AI_SERVICE_UNAVAILABLE`，其他功能不受影响。AI 功能目前只用模拟服务测试过，尚未接入真实模型验证。

## 规则

- **定级**：15 题自评。下一题难度按步长 120→40 调整，结束后以表现分作为初始 Rating。
- **巅峰赛**：四选一，Elo 期望得分；K 值按已赛场次取 40 / 24 / 16。
- **万强赛**：Rating ≥ 1900 时开放，按释义拼写六级词，K 值 ×1.25。
- **练习战**：熟练度 `R(t)=2^(-t/稳定度)`；认识 ×2.2（首次 ×1.5），模糊 ×1.15，不认识重置为 0.5 天。稳定度 ≥ 21 天记为已掌握。
- **影子对决**：取 25–35 天前最接近 30 天、至少 3 个单词的一天（按 UTC 日期，最多 30 题），统一以四选一重做。当时“认识”或答对记为正确。不影响 Rating。

## 测试

```bash
cd backend && .venv/bin/python -m pytest
cd frontend && npm run build    # 含 tsc --noEmit
```

## AI 辅助构建标注

按《Python 期末设计题目要求》第 2 条标注：

| 范围 | 来源 |
|---|---|
| `backend/`（含测试与脚本）、`frontend/`、本 README | 由 AI Agent 依据 `PLAN.md` 生成，源码文件首行有标注 |
| `PLAN.md`、`data/` | 项目已有内容，不在本次 AI Agent 生成范围内 |
