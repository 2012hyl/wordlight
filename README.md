# 词光 · 中考背单词

上海中考英语词汇（1724 条）的静态背单词应用：**教学卡 → 认 → 写 → 读**，按间隔复习调度，语音全链路可用。零构建、零后端也能跑。

## 运行

双击 `启动.cmd`（需要本机有 Python），浏览器会打开 `http://localhost:8000/`。

直接双击 `index.html` 也能用，但浏览器会禁用麦克风，跟读关会自动降级成「听音 + 继续」。

## 功能

- **教学卡**：单词、音标、多义项（按词性分行）；每个词都能展开「怎么读」，音节和重音由音标自动切分，`ability` 用人工写的版本
- **认**：默认 3 选 1（设置里可改 2/3/4），干扰项取同词性、且避开与正确释义共用汉字的近义词
- **写**：只给中文首义，拼错显示字母格（写对的绿、要改的 `?`），第二次错后揭示，可给首字母提示
- **读**：`SpeechRecognition` 识别，支持多候选与近似匹配，显示相似度；同时用 `MediaRecorder` 录音，可回放自己的发音；识别不可用时退回「录音对照」，不扣分
- **听音复习**：到期的词（box ≥ 1）自动跳过教学卡，先「听音选中文」再「听写拼写」，把语音变成检索通道；可在设置里关掉
- **复习**：每个词独立 `box`/`due`，间隔 0/1/3/7/14/30 天；每日队列 = 到期复习（≤ `reviewCap`）+ 新词（5/10/20）；答错的词当天回到本队队尾
- **学习报告**：最近 7 天的首答正确、拼写、跟读、用时、易错模式；可生成 AI 点评并按建议调整每日新词/复习上限（无后端时用规则版）
- **语音设置**：自动播报、朗读语速（慢/正常/快）、英式/美式口音；音色自动选本机最好的英语语音
- **设置**：选项数、每日新词、听音复习、跟读关、自动播报、语速、口音、深色模式；进度存在 `localStorage`

## 目录

```
index.html          单文件应用（HTML + CSS + JS，无依赖）
data/words.js       预编译词库（1724 条，含 senses 多义项）
data/pron.js        音标切出的音节/重音数据（1723 条，TTS 节奏参考）
data/coach.js       点评后端地址（可选配置）
functions/api/coach.js  Cloudflare Pages Function：AI 点评代理（Origin 白名单 + 限流）
gen_words.py        从源数据生成 data/words.js 的清洗脚本
gen_pron.py         从音标生成 data/pron.js 的切分脚本
启动.cmd            本地起 HTTP 服务（python -m http.server 8000）
预览/*.png          界面截图
```

## 数据

- 词汇、音标、释义来自 `上海中考英语词汇2026/index.json`（考点词表）
- 上游项目：[designfuchen/word-atlas](https://github.com/designfuchen/word-atlas)，**CC BY 4.0**
- `gen_words.py` 负责：`aux .v.` 归一、补丁词（`born`/`can`/`far`）、同义行拆分、专名放行、补音标、多义项拆分；改完重跑即可
- `gen_pron.py` 只按 IPA 的元音核切音节、取 `ˈ` 作重音，不调模型；长词/复合词切分仅作参考
- 目前 3 个缩写（A.M. / P.E. / P.M.）与 46 个 B2+ 词没有入口，等词库页

## 学习报告与 AI 点评

前端「设置 → 本周报告与 AI 点评」：

- 报告页的数字全部在本机计算，事件日志存 `localStorage['dw.events']`（上限 3000 条，含`单词 / 认 / 写 / 读 / 听写 / 尝试次数 / 用时 / 错误样本 / 错因标签`）
- 报告页有「错因档案」：按双写辅音、不发音字母、元音组合、听音混淆、义近/形近等规则聚合最近 30 天的错误，每类可直接开一个 3 词「纠错包」；首页「本周报告 · 错因档案」是入口
- 答错选择题会直接指出「你选的是哪个词的释义」，并记进错因档案
- 点「生成 AI 点评」时只发送聚合 JSON，**不发送录音、不发送逐词明细**
- 没有可用的后端时自动退回规则版（本机生成点评与计划建议），不会阻塞

### 部署后端（Cloudflare Pages Function）

1. 把本仓库接到 Cloudflare Pages（构建输出目录留空/根目录），`functions/` 会被自动识别
2. 在 Pages → Settings → Environment variables 添加：
   - `DEEPSEEK_API_KEY`（必需）
   - `ALLOWED_ORIGINS`（可选，逗号分隔；默认 `https://2012hyl.github.io`）
   - `DEEPSEEK_MODEL`（可选，默认 `deepseek-chat`）
   - `COACH_KV`（可选，绑定 KV 后限流跨实例持久化）
3. 得到 `https://<你的项目>.pages.dev`：
   - 直接访问 Pages 域名时无需配置，前端用同源 `/api/coach`
   - 如果网页只在 GitHub Pages，在 `data/coach.js` 填 `window.DW_COACH_API = 'https://<你的项目>.pages.dev/api/coach';`（默认白名单已允许 `https://2012hyl.github.io`）

### 后端限制

- 只允许同源或 `ALLOWED_ORIGINS` 白名单的 `Origin`；无 `Origin` 的请求直接 403
- 只接受 `POST /api/coach` + `application/json`，body ≤ 12KB，`v` 必须为 1
- 每 IP 每小时 20 次（无 KV 时按 isolate 内存计数，有 KV 时持久化）
- 入参按字段逐项 clamp，模型输出再做 schema 校验：`newPerDay` 5–20、`reviewCap` 5–40、`focus` 最多 3 个且必须在 `weakWords` 里
- `DEEPSEEK_API_KEY` 只存在服务端；key 不会下发到浏览器
- 超时 18s；上游失败返回 502，前端退回规则版

> 注意：Origin 校验能挡住浏览器里其它站点直接调用，但挡不住拿到地址后用 curl 伪造 Origin 的人。真正防滥用要靠 KV 限流 + Cloudflare 侧配额；要更强的身份校验，再加一次站点 token 或 Cloudflare Access。

## 已知限制

- 音节切分是音标启发式：`different`、`vegetable` 这类会按音标数切成 2 段，和词典的 3 段不完全一致
- 录音回放需要麦克风；`file://` 和部分浏览器只能用「听音 + 继续」
- 语音识别依赖浏览器（Chrome / Edge）与网络，识别质量受口音和环境噪声影响
- 没有词库页、没有云端同步；换设备要重新开始

## 部署

纯静态站点：把 `index.html`、`data/words.js`、`data/pron.js`、`data/coach.js` 上传到任意 HTTPS 静态托管（GitHub Pages / Netlify / Nginx）即可，`启动.cmd` 只用于本地。
AI 点评需要额外的 Cloudflare Pages Function（见上）。
