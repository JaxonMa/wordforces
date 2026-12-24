# Wordforces 完整开发与实现计划书

> **项目名称**：Wordforces
> **适用对象**：负责全栈编码实现、测试验证与仓库交付的 AI Agent  
> **文档性质**：前后端共享契约 + 后端架构与算法 + Material Design 3 前端规范 + 工程交付流程（唯一事实源）

---

## 0. 执行 Agent 核心纪律与工具使用要求

1. **工具链与环境隔离**：
   - **Git 版本控制**：必须使用 `git` 管理全过程。项目初始化时检查 `.git`，若未初始化则执行 `git init` 并绑定远端仓库 `https://github.com/JaxonMa/wordforces.git`；配置 `.gitignore`（严格忽略 `.env`、`.venv/`、`node_modules/`、`__pycache__/`、`*.db`、`backend/static/generated/`、`.DS_Store`）。
   - **分阶段推送**：每完成第 7 节中的一个阶段并跑通对应测试，必须执行 `git add` → `git commit` → `git push -u origin main`。
   - **敏感信息管理**：所有密钥与环境配置写入 `.env`（不入库），并在仓库中提供 `.env.example` 模板。
   - **虚拟环境与包管理**：后端使用 Python 3.11+（`python -m venv .venv`），前端使用 Node.js + Vite + npm。允许在虚拟环境中使用任何所需的第三方库或 GitHub 开源项目。
   - **验证工具**：使用 `pytest`、`httpx`/`TestClient`、`curl`、TypeScript 类型检查（`tsc --noEmit`）、生产构建（`npm run build`）及浏览器端到端自测验证每个阶段。
2. **禁止任何 AI 废话与无用 Slogan（硬性红线）**：
   - 产品 UI、按钮文案、空态提示、错误提示、AI 助记/诊断输出**严禁**出现任何空洞口号、鸡汤废话、AI 客套话或无用宣传语（如“开启你的智慧背词之旅”“AI 赋能高效记忆”“加油你可以的”“作为人工智能……”等）。
   - 所有界面文本必须**简短、直接、信息密度高**（保留第 2.2 节规定的幽默武侠段位称号与项目标题，其余交互文案以数据、操作和结果为核心）。
   - AI 辅助构建的说明仅按《Python 期末设计题目要求》写进根目录 `README.md` 与源码模块注释中，不污染产品界面。
3. **已有数据复用**：
   - 直接复用仓库内 `data/raw/{cet4,cet6,ielts,toefl}.jsonl` 与 `data/ratings.json`（12,895 个单词 Rating，800–3500 分）。

---

## 1. 技术栈与目录结构

- **后端**：Python 3.11+ / FastAPI / Uvicorn / Pydantic v2 / SQLite + SQLAlchemy 2.0 / `PyJWT` / `passlib[bcrypt]` / `python-dotenv` / `httpx` / `pytest`
- **前端**：React 18 / TypeScript / Vite / `react-router-dom` v6 / Material Design 3 (Material You) Token 系统 + `@material/web`（或 MUI v6 MD3 主题）/ `recharts`（Rating 曲线与记忆曲线图表）

```text
wordforces/
├── .gitignore
├── README.md                    # 含项目说明、启动方式及 AI 辅助构建范围标注
├── PLAN.md                      # 本计划书（唯一事实源）
├── data/                        # 已有词库与词频 Rating（只读）
├── backend/
│   ├── .env.example
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py              # FastAPI 入口、CORS、静态文件、全局异常
│   │   ├── config.py            # .env 配置加载
│   │   ├── database.py          # SQLite Engine & Session
│   │   ├── core/                # 核心领域算法
│   │   │   ├── rating_engine.py # Codeforces 风格 Rating 与十段位映射
│   │   │   ├── vocab_estimator.py # 词汇量 <-> Rating 双向区间换算、定级选题
│   │   │   ├── memory_curve.py  # 遗忘曲线熟练度预测与复习调度
│   │   │   └── shadow_duel.py   # 影子对决基准日检索与胜负结算
│   │   ├── models/              # ORM 与 Pydantic Schema
│   │   ├── services/            # word_bank.py, auth_service.py, duel_service.py, ai_service.py
│   │   └── routers/             # health, auth, words, placement, ranked, practice, shadow_duel, profile, ai
│   └── tests/                   # 单元测试与端到端冒烟测试
└── frontend/
    ├── .env.example
    ├── package.json
    └── src/
        ├── theme/               # MD3 Light/Dark 色板 Tokens 与十段位专属配色
        ├── api/                 # 统一 fetch 客户端与错误拦截
        ├── components/          # MD3 卡片、段位徽章、Navigation Rail/Bar、图表等
        └── pages/               # 登录、定级、大厅、练习、巅峰/万强赛、影子对决、排行榜、换算器、AI 辅助
```

---

## 2. 共享契约：全局约定、枚举与段位配色

### 2.1 全局协议与错误体
- **Base URL**：`/api/v1`；**鉴权头**：`Authorization: Bearer <access_token>`（除 `/health`、`/auth/register`、`/auth/login`、`/vocab/convert` 外均需鉴权）。
- **时间格式**：ISO 8601 UTC 字符串（如 `"2026-12-24T12:00:00Z"`）。
- **空值与分页**：响应允许为空的字段显式返回 `null`；列表为空返回 `[]`；分页 Query 默认 `page=1, page_size=20`（最大 `100`），返回 `{"items": [], "total": 0, "page": 1, "page_size": 20}`。
- **统一错误体**：
  ```json
  { "error": { "code": "STRING_ENUM_CODE", "message": "简明错误说明", "details": null } }
  ```
  - 错误码：`VALIDATION_ERROR` (400)、`UNAUTHORIZED` (401)、`INVALID_CREDENTIALS` (401)、`RATING_TOO_LOW` (403)、`PLACEMENT_REQUIRED` (403)、`NOT_FOUND` (404)、`USERNAME_TAKEN` (409)、`SESSION_ALREADY_FINISHED` (409)、`DUPLICATE_SUBMISSION` (409)、`SHADOW_UNAVAILABLE` (409)、`AI_SERVICE_UNAVAILABLE` (503)、`INTERNAL_ERROR` (500)。

### 2.2 核心枚举、业务常量与十段位专属配色
- **常量**：`DEFAULT_INITIAL_RATING = 1500`，`MIN_USER_RATING = 0`（**上不封顶**），`CHAMPIONSHIP_MIN_RATING = 1900`，`PLACEMENT_QUESTION_COUNT = 15`，`SHADOW_LOOKBACK_MIN_DAYS = 25`，`SHADOW_LOOKBACK_TARGET_DAYS = 30`。
- **枚举**：
  - `BookId`: `"cet4" | "cet6" | "ielts" | "toefl" | "all"`
  - `Judgment`: `"known" | "fuzzy" | "unknown"`
  - `GameMode`: `"placement" | "ranked" | "championship" | "practice" | "shadow_duel"`
  - `DuelStatus`: `"available" | "unavailable" | "in_progress" | "completed"`
  - `DuelResult`: `"win" | "lose" | "draw"`
- **十段位（沿用 Codeforces 区间，颜色美观、有层级信息量且严格互不混用）**：
  - **硬性视觉规范**：**严禁**使用 Codeforces 原版“首字黑 + 其余红”的双色拼接方案；每个段位**仅使用唯一一种独特纯色**（`color_hex`），Light/Dark 模式的容器底色与高亮字色均由该段位唯一主色派生，确保 10 个段位之间一眼可辨、无任何色彩复用或混淆。

| `tier_key` | `tier_name` | Rating 区间 | `color_hex`（唯一主色） | Light 容器底色 | Dark 高亮字色 |
|---|---|---|---|---|---|
| `latrine_rookie` | 初出茅厕 | `< 1200` | `#64748B`（石板灰） | `#F1F5F9` | `#94A3B8` |
| `martial_novice` | 武力小白 | `1200–1399` | `#16A34A`（翡翠绿） | `#DCFCE7` | `#4ADE80` |
| `ordinary_warrior` | 普通武师 | `1400–1599` | `#0891B2`（湖水青） | `#CFFAFE` | `#22D3EE` |
| `jianghu_adept` | 江湖好手 | `1600–1899` | `#2563EB`（钴蓝色） | `#DBEAFE` | `#60A5FA` |
| `sword_grandmaster` | 剑客宗师 | `1900–2099` | `#7C3AED`（紫罗兰） | `#EDE9FE` | `#A78BFA` |
| `peerless_sword_saint` | 无双剑圣 | `2100–2299` | `#C026D3`（洋红色） | `#FAE8FF` | `#E879F9` |
| `young_martial_immortal` | 少年武仙 | `2300–2399` | `#D97706`（琥珀金） | `#FEF3C7` | `#FBBF24` |
| `young_martial_god` | 少年武神 | `2400–2599` | `#EA580C`（烈焰橙） | `#FFEDD5` | `#FB923C` |
| `supreme_patriarch` | 无上祖师 | `2600–2999` | `#DC2626`（朱砂红） | `#FEE2E2` | `#F87171` |
| `demon_sovereign_ring` | 魔尊六道仙人RING | `>= 3000` | `#18181B`（玄墨黑） | `#E4E4E7` | `#FAFAFA` |

---

## 3. API 接口清单与核心 Schema

### 3.1 基础数据结构
- **`RankInfo`**：`{ "tier_key", "tier_name", "color_hex", "min_rating", "max_rating" }`（最高段位 `max_rating` 为 `null`）。
- **`UserProfile`**：`{ "id", "username", "rating", "max_rating", "is_calibrated", "championship_unlocked", "vocab_estimate": { "min", "max" }, "rank": RankInfo, "created_at" }`。
- **`WordDetail`**：`{ "word", "rating", "books": [...], "us_phonetic", "uk_phonetic", "translations": [{"type", "translation"}], "phrases": [{"phrase", "translation"}], "sentences": [{"sentence", "translation"}] }`。

### 3.2 全部端点定义
1. **系统与认证**：
   - `GET /api/v1/health` → `{"status": "ok", "word_count": 12895, "ai_enabled": false, "timestamp": "..."}`
   - `POST /api/v1/auth/register` (`username` 3..32, `password` 6..64) → `201 {"access_token", "token_type": "bearer", "user": UserProfile}`
   - `POST /api/v1/auth/login` → `200` 同上
   - `GET /api/v1/auth/me` → `200 UserProfile`
2. **词库与双向区间换算**：
   - `GET /api/v1/words/{word}` → `200 WordDetail`
   - `GET /api/v1/vocab/convert?rating=...` 或 `?vocab_size=...`（二选一）→ `200 {"direction": "rating_to_vocab"|"vocab_to_rating", "input_value", "vocab_range": {"min","max"}|null, "rating_range": {"min","max"}|null, "rank": RankInfo}`
3. **定级赛（Placement）**：
   - `POST /api/v1/placement/start` (`{}` 或 `{"initial_guess_rating": 1500}`) → `201 {"session_id", "total_questions": 15, "current_index": 0, "current_estimated_rating": 1500, "question": {"question_index", "word", "word_rating", "us_phonetic", "uk_phonetic"}}`（已定级用户 `is_calibrated == true` 禁止重开定级洗分，返回 `409 SESSION_ALREADY_FINISHED`）
   - `POST /api/v1/placement/answer` (`{"session_id", "question_index", "judgment"}`) → `200 {"session_id", "answered_index", "word_detail", "rating_before", "rating_after", "delta", "is_completed", "next_question"}`
   - `POST /api/v1/placement/finish` (`{"session_id"}`) → `200 {"session_id", "final_rating", "performance_rating", "vocab_estimate": {"min","max"}, "rank": RankInfo, "known_count", "fuzzy_count", "unknown_count"}`
4. **巅峰赛（Ranked）与巅峰万强赛（Championship）**：
   - `POST /api/v1/ranked/start` (`{"book_id": "all"}`) → `201 {"match_id", "word", "word_rating", "us_phonetic", "uk_phonetic", "options": [{"option_id": "A".."D", "translation"}]}`（要求 `is_calibrated == true`）
   - `POST /api/v1/ranked/answer` (`{"match_id", "selected_option_id"}`) → `200 {"match_id", "is_correct", "correct_option_id", "word_detail", "rating_before", "rating_after", "delta", "expected_score", "k_factor", "rank": RankInfo}`
   - `POST /api/v1/championship/start` (`{}`) → `201 {"match_id", "word_rating", "word_length", "first_letter", "translations": [{"type", "translation"}]}`（从 `cet6` 抽取，要求 `rating >= 1900`，否则 `403 RATING_TOO_LOW`）
   - `POST /api/v1/championship/answer` (`{"match_id", "answer_text"}`) → `200 {"match_id", "is_correct", "expected_word", "word_detail", "rating_before", "rating_after", "delta", "expected_score", "k_factor", "rank": RankInfo}`
   - `GET /api/v1/leaderboard?page=1&page_size=20&championship_only=false` → 分页 `{"position", "user_id", "username", "rating", "rank": RankInfo, "is_calibrated"}`
5. **练习战（Practice & 记忆曲线）**：
   - `GET /api/v1/practice/queue?book_id=cet4&limit=20` → `200 {"book_id", "due_count", "new_count", "items": [{"word_detail", "is_review", "predicted_familiarity", "stability_days", "repetition", "last_reviewed_at"}]}`
   - `POST /api/v1/practice/review` (`{"word", "book_id", "judgment"}`) → `200 {"word", "predicted_familiarity_after", "stability_days", "repetition", "lapses", "next_review_at"}`
   - `GET /api/v1/practice/stats` → `200 {"total_learned", "due_now", "average_familiarity", "by_book": {"cet4": {"learned", "mastered"}, ...}}`
6. **影子对决（Shadow Duel）**：
   - `GET /api/v1/shadow-duel/status` → `200 {"status": "available"|"unavailable", "shadow_date", "shadow_question_count", "shadow_correct_count", "unavailable_reason"}`
   - `POST /api/v1/shadow-duel/start` (`{}`) → `201 {"duel_id", "shadow_date", "total_questions", "questions": [{"question_index", "word", "word_rating", "us_phonetic", "uk_phonetic", "options"}]}`
   - `POST /api/v1/shadow-duel/answer` (`{"duel_id", "question_index", "selected_option_id"}`) → `200 {"duel_id", "question_index", "is_correct", "correct_option_id", "shadow_was_correct"}`
   - `POST /api/v1/shadow-duel/finish` (`{"duel_id"}`) → `200 {"duel_id", "shadow_date", "total_questions", "current_correct_count", "shadow_correct_count", "result": "win"|"lose"|"draw"}`
7. **Rating 历史与本地 AI 辅助（加分项）**：
   - `GET /api/v1/profile/rating-history?limit=50` → `200 {"items": [{"id", "mode", "word", "rating_before", "rating_after", "delta", "created_at"}]}`
   - `POST /api/v1/ai/diagnose` (`{}`) → `200 {"summary", "strengths": [...], "weaknesses": [...], "recommended_book", "model_name"}`
   - `POST /api/v1/ai/mnemonic` (`{"word"}`) → `200 {"word", "explanation", "humor_story", "model_name"}`
   - `POST /api/v1/ai/quiz` (`{"target_words": [...], "style": "wuxia"}`) → `200 {"story_passage", "blanks": [{"index", "expected_word", "hint"}], "model_name"}`
   - `POST /api/v1/ai/word-image` (`{"word"}`) → `200 {"word", "image_url", "prompt_used", "model_name"}`

---

## 4. 后端核心算法与持久化设计

### 4.1 Codeforces 风格用户 Rating 计算与活动积分引擎（`rating_engine.py`）
1. **单题期望得分（Elo Logistic 模型）**：
   $$E(R_u, r_w) = \frac{1}{1 + 10^{(r_w - R_u) / 400}}$$
   实际得分 $s \in \{0.0, 0.5, 1.0\}$（巅峰赛/万强赛答对 `1.0`、答错 `0.0`；定级赛 `known=1.0`、`fuzzy=0.5`、`unknown=0.0`）。
2. **动态 $K_u$ 衰减与活动权重**：
   - 统计用户历史 Rated 作答次数 $n_{rated}$（`answer_logs` 中 `mode` 为 `ranked` 或 `championship` 的记录数）：
     - $n_{rated} < 30$：`base_k = 40`；$30 \le n_{rated} < 100$：`base_k = 24`；$n_{rated} \ge 100$：`base_k = 16`。
   - 活动权重：`ranked` 为 `1.0x`；`championship`（要求实时 `rating >= 1900`，掉出 1900 即重新锁定）为 `1.25x`。
   - 原始变化量 `raw_delta`（使用标准四舍五入，不用 Python 银行家舍入）：
     - `raw_delta = round_half_away_from_zero(k_factor * (s - E))`
     - **高分上不封顶保底**：因词库最高 `r_w = 3500`，当用户 `R_u > 3500` 时若答对（`s == 1.0`）且 `raw_delta < 1`，强制 `raw_delta = 1`；若答错（`s == 0.0`）且 `raw_delta > -1`，强制 `raw_delta = -1`。
   - **不变量强制约束**：
     - `rating_after = max(MIN_USER_RATING, rating_before + raw_delta)`（下限 `0`，**上不封顶**）
     - `delta = rating_after - rating_before`（确保 `rating_before + delta == rating_after` 恒成立，`max_rating = max(max_rating, rating_after)`）。
3. **定级赛自适应与 Performance Rating 二分求解（`/placement/*`）**：
   - 答题过程中仅更新会话内的 `current_estimated_rating`（不提前写入 `users.rating`），使用递减步长（$K_{plc}$ 从 `120` 线性衰减至 `40`）实时向当前估计分附近抽取下一题，快速覆盖 800–3500 区间。
   - `/placement/finish` 时，基于全部 15 题 $(r_i, s_i)$ 令 $S_{act} = \sum_{i=1}^{15} s_i$，在动态钳位区间 $[L, H] = [\max(400, \min(r_i) - 300),\; \min(3500, \max(r_i) + 300)]$ 内二分求解满足 $\sum_{i=1}^{15} \frac{1}{1 + 10^{(r_i - R_{perf})/400}} = S_{act}$ 的整数 $R_{perf}$（全对取 $H$，全错取 $L$），将其作为 `final_rating` 与 `performance_rating` 写入 `users.rating` / `users.max_rating`，置 `is_calibrated = True` 并写入首条 `answer_logs` 基准记录。
4. **选词匹配窗口与 Unrated 隔离**：
   - `ranked` 按 `[clamp(R_u, 900, 3400) - 250, clamp(R_u, 900, 3400) + 250]` 匹配词库；`championship` 从 `cet6` 中按 `[max(1700, min(R_u, 3200) - 250), min(3500, R_u + 300)]` 匹配词库，且均避开用户最近 20 题已作答单词防刷分。
   - `practice` 与 `shadow_duel` 为 Unrated 模式，**不修改** `users.rating`。

### 4.2 词汇量换算、记忆曲线与影子对决
- **`vocab_estimator.py`**：
  - `rating -> vocab_range`：计算 $E_{vocab}(R) = 1000 + \sum_{w \in 12895} \frac{1}{1 + 10^{(r_w - R)/400}}$，输出 $[\lfloor 0.92 V \rfloor, \lceil 1.08 V \rceil]$。
  - `vocab_size -> rating_range`：二分反求中心 $R^*$，输出 $[\max(0, R^* - 70), R^* + 70]$。
- **`memory_curve.py`**：
  - 实时预测熟练度 $R(t) = \exp(-\ln 2 \cdot \Delta\text{days} / \text{stability\_days})$；
  - 复习更新：`known` 稳定度 $\times 2.2$（首次 $\times 1.5$），`fuzzy` $\times 1.15$，`unknown` 重置为 `0.5` 天并计 `lapses += 1`。队列优先推送 `next_review_at <= now` 的到期词，不足则按用户当前 Rating 附近补齐新词。
- **`shadow_duel.py`**：
  - 在 `answer_logs` 中检索距今 `25..35` 天内最接近 `30` 天前且至少有 3 条作答记录的日期作为 `shadow_date`，锁定该日题目快照供用户重做并对比 `current_correct_count` 与 `shadow_correct_count`。

### 4.3 数据库、并发与 AI 降级
- **SQLite 表**：`users`、`answer_logs`、`game_sessions`（`payload_json` 存题目与作答状态，防篡改）、`user_word_memory`。
- **幂等与事务**：同会话已结束返回 `409 SESSION_ALREADY_FINISHED`，同 `question_index` 重复提交返回 `409 DUPLICATE_SUBMISSION`；Rating 更新与流水写入同事务原子提交。
- **AI 服务（`ai_service.py`）**：对接 `.env` 中 `LLM_BASE_URL`（如 Ollama）与 `IMAGE_GEN_BASE_URL`，超时 `15s`；`AI_ENABLED=false` 或离线时返回 `503 AI_SERVICE_UNAVAILABLE`。Prompt 必须强制模型输出简练结构化 JSON，禁止废话。

---

## 5. 前端 Material You (MD3) 视觉与配色方案（对标 `myaccount.google.com`）

### 5.1 配色原则：严格禁止 MD1/MD2 单色调方案
- **禁止**使用 MD1/MD2 时代的“纯白底 + 灰色分割线 + 单一主色 + 黑色重阴影”单调风格。
- **必须**对标 `myaccount.google.com` 的 **Material You (Material Design 3)** 多彩动态色调体系：
  1. **蓝色调中性表面阶梯（Tinted Neutral Surfaces）**：用 `surface` → `surface-container-low` → `surface-container` → `surface-container-high` 的冷蓝灰微调色阶区分页面层级（Elevation by Tonal Fill），取代生硬边框与重阴影。
  2. **多色相功能区协调搭配（Multi-Hue Tonal Containers）**：首页大厅、导航图标容器、统计卡片、状态徽章参照 Google Account 首页的多彩模块化设计，结合 Google Blue（主导航/巅峰赛）、Cyan-Teal（练习战/记忆曲线）、Amethyst Violet（万强赛/AI 炼丹房）、Emerald Green（掌握/正确）、Warm Amber（模糊/待复习）、Coral Rose（错题/警告）形成丰富且统一的视觉节奏（仍与第 2.2 节十段位专属色严格隔离）。

| 色彩角色 (Material You Token) | Light Mode | Dark Mode | 视觉用途（对标 `myaccount.google.com`） |
|---|---|---|---|
| `surface` | `#F8FAFD` | `#111318` | 页面主画布（微蓝调柔白 / 深空墨蓝） |
| `surface-container-lowest` | `#FFFFFF` | `#0B0D11` | 单词主考卡、输入焦点容器 |
| `surface-container-low` | `#F0F4F9` | `#1B1F27` | 左侧 Navigation Rail / 次级面板 |
| `surface-container` | `#E9EEF6` | `#232832` | 默认 Filled Card、统计卡片底色 |
| `surface-container-high` | `#DDE3EA` | `#2D3340` | 弹窗 Dialog、悬浮菜单、顶部搜索/状态栏 |
| `on-surface` / `on-surface-variant` | `#1F1F1F` / `#444746` | `#E3E3E3` / `#C4C7C5` | 主正文 / 音标与辅助说明 |
| `outline` / `outline-variant` | `#747775` / `#C4C7C5` | `#8E918F` / `#444746` | Outlined 控件描边与极细分隔 |
| `primary` / `on-primary` | `#0B57D0` / `#FFFFFF` | `#A8C7FA` / `#062E6F` | Google Blue：主行动按钮、激活态 |
| `primary-container` / `on-primary-container` | `#D3E3FD` / `#041E49` | `#0842A0` / `#D3E3FD` | Tonal 按钮、巅峰赛/Rating 概览卡片 |
| `secondary` / `on-secondary` | `#00639B` / `#FFFFFF` | `#7FCFFF` / `#003355` | 碧海青：练习战、影子对决、筛选 Chip |
| `secondary-container` / `on-secondary-container` | `#C2E7FF` / `#001D35` | `#004A77` / `#C2E7FF` | 记忆曲线与复习队列胶囊底色 |
| `tertiary` / `on-tertiary` | `#65558F` / `#FFFFFF` | `#D0BCFF` / `#381E72` | 紫晶调：万强赛、AI 炼丹房强调 |
| `tertiary-container` / `on-tertiary-container` | `#EADDFF` / `#21005D` | `#4F378B` / `#EADDFF` | AI 助记与万强赛提示容器 |
| **语义色：认识 (`known`)** | `#146C2E` / 容器 `#C4EED0` | `#6DD58C` / 容器 `#0F5223` | 答对、认识、掌握率达标 |
| **语义色：模糊 (`fuzzy`)** | `#B06000` / 容器 `#FEEFC3` | `#FDD663` / 容器 `#5F3700` | 模糊判定、到期复习提醒 |
| **语义色：不认识 (`unknown`/Error)** | `#B3261E` / 容器 `#F9DEDC` | `#F2B8B5` / 容器 `#8C1D18` | 答错、不认识、校验错误 |
| **模块图标多彩容器（大厅卡片）** | 蓝 `#D3E3FD` · 青 `#B5F2DA` · 紫 `#EADDFF` · 琥珀 `#FEEFC3` | 深蓝 `#0842A0` · 深青 `#00513D` · 深紫 `#4F378B` · 深金 `#5F3700` | 对标 Google Account 首页各功能模块的彩色圆形/圆角图标徽章 |

### 5.2 排版、形状与交互细节
- **字体**：`'Google Sans', 'Roboto', 'Noto Sans SC', system-ui, sans-serif`；Rating 与统计数字启用 `font-variant-numeric: tabular-nums`。
- **Expressive 圆角**：仪表盘大卡片 `24px`–`28px`、嵌套小卡片 `16px`、按钮与 Filter Chip 全圆角 `9999px`；交互采用 MD3 **State Layer**（悬浮 8%、按压 12% 透明叠加态）与 Ripple 水波纹。
- **响应式导航**：桌面端使用左侧 **Navigation Rail**，移动端自动切换底部 **Navigation Bar**；支持一键切换浅色/深色主题。

---

## 6. 前端路由、交互状态机与本地策略

- **路由清单**：`/login`（公开）、`/converter`（公开）、`/placement`（定级赛）、`/`（武林大厅仪表盘：个人 Rating/段位/词汇量区间、Rating 折线图、各模式入口）、`/practice`（练习战）、`/ranked`（Segmented Button 切换普通巅峰赛与 1900+ 解锁的万强赛）、`/shadow-duel`（影子对决）、`/leaderboard`（排行榜）、`/ai-lab`（AI 诊断/助记/语境填空/生图）。
- **答题状态机**：`idle` → `loading` → `question_ready` → `submitting` → `feedback`（展示 `delta`、`expected_score`、`k_factor`）→ `completed` | `error`。
- **本地缓存**：`localStorage` 存储 `wf_access_token` 与 `wf_theme_mode`；`401` 自动清 Token 跳 `/login`，`503 AI_SERVICE_UNAVAILABLE` 在对应卡片内展示精简降级提示（不阻断主流程）。

---

## 7. 增量实施阶段与 Git 推送检查点

1. **Phase 0：工程初始化与远端绑定**
   - 初始化 `.gitignore`、Git 仓库（`origin -> https://github.com/JaxonMa/wordforces.git`）、`backend/.venv` 与 `frontend/` Vite 骨架、`.env.example`。
   - **检查点**：`git commit` 并 `git push -u origin main`。
2. **Phase 1：MVP 闭环（词库 + 认证 + Codeforces Rating 引擎 + 定级赛 + 大厅）**
   - 后端实现 `word_bank.py`、`rating_engine.py`、`vocab_estimator.py`、`/health`、`/auth/*`、`/vocab/convert`、`/placement/*`。
   - 前端实现 MD3 主题系统、`/login`、`/placement`、`/`。
   - **检查点**：`pytest` 单测通过 + `npm run build` 无错 + 端到端注册定级跑通 → `git commit` & `git push`。
3. **Phase 2：核心玩法（练习战 + 巅峰赛 + 万强赛 + 排行榜 + 换算器）**
   - 后端实现 `memory_curve.py`、`/words/{word}`、`/practice/*`、`/ranked/*`、`/championship/*`、`/leaderboard`、`/profile/rating-history`。
   - 前端实现 `/practice`、`/ranked`（含 1900 分锁定逻辑）、`/leaderboard`、`/converter`。
   - **检查点**：`pytest` 覆盖 `403 PLACEMENT_REQUIRED`、`403 RATING_TOO_LOW` 与记忆曲线调度 + `npm run build` 通过 → `git commit` & `git push`。
4. **Phase 3：影子对决 + 本地 AI 加分项 + 全量验收**
   - 后端实现 `shadow_duel.py`、`/shadow-duel/*`、`ai_service.py`、`/ai/*` 及全量 `test_api_smoke.py`。
   - 前端实现 `/shadow-duel`（含 `unavailable` 空态）、`/ai-lab` 与 `503` 降级。
   - **检查点**：全量 `pytest` 通过 + 前端无控制台报错 + `README.md` 完善（含 AI 辅助标注）→ `git commit` & `git push`。
