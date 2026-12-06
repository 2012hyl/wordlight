# 词光 · 中考背单词

上海中考英语词汇（1724 条）的静态背单词应用：**教学卡 → 3 选 1 → 拼写 → 跟读**，按间隔复习调度。零后端、零构建。

## 运行

双击 `启动.cmd`（需要本机有 Python），浏览器会打开 `http://localhost:8000/`。

直接双击 `index.html` 也能用，但浏览器会禁用麦克风，跟读关会自动降级成「听音 + 继续」。

## 功能

- **教学卡**：单词、音标、多义项（按词性分行）；`ability` 另带「怎么读」发音指导
- **认**：默认 3 选 1（设置里可改 2/3/4），干扰项取同词性、且避开与正确释义共用汉字的近义词
- **写**：只给中文首义，拼错显示字母格（写对的绿、要改的 `?`），第二次错后揭示，可给首字母提示
- **读**：`SpeechRecognition` 识别，两次不中视为「未记录」，不扣分
- **复习**：每个词独立 `box`/`due`，间隔 0/1/3/7/14/30 天；每日队列 = 到期复习（≤20）+ 新词（5/10/20）；答错的词当天回到本轮队尾
- **设置**：选项数、每日新词、跟读关、自动播报、口音、深色模式；进度存在 `localStorage`

## 目录

```
index.html        单文件应用（HTML + CSS + JS，无依赖）
data/words.js     预编译词库（1724 条，含 senses 多义项）
gen_words.py      从源数据生成 data/words.js 的清洗脚本
启动.cmd          本地起 HTTP 服务（python -m http.server 8000）
预览/*.png         界面截图
```

## 数据

- 词汇、音标、释义来自 `上海中考英语词汇2026/index.json`（考点词表）
- 上游项目：[designfuchen/word-atlas](https://github.com/designfuchen/word-atlas)，**CC BY 4.0**
- `gen_words.py` 负责：`aux .v.` 归一、补丁词（`born`/`can`/`far`）、同义行拆分、专名放行、补音标、多义项拆分；改完重跑即可
- 目前 3 个缩写（A.M. / P.E. / P.M.）与 46 个 B2+ 词没有入口，等词库页

## 已知限制

- 发音指导只有 `ability` 一条；其余词只有音标 + TTS
- 没有词库页、没有听音选义、没有云端同步；换设备要重新开始
- 语音识别依赖浏览器（Chrome / Edge）与网络，`file://` 下不可用

## 部署

纯静态站点：把 `index.html` 和 `data/words.js` 上传到任意 HTTPS 静态托管（GitHub Pages / Gitee Pages / Netlify / Nginx）即可，`启动.cmd` 只用于本地。
