# GACC 档案库 — 设计契约

> 本文档以**仓库当前实现**为准。上一版写于站点初建时（浅色纸面、overview/worldview 两页），
> 与现在的深色成品已不一致，本次按实际取值重写。

## 目标
把 SCP 风格的世界观资料整理成一个可点击查阅的多页面静态档案库网站。全站统一挂 GACC 徽章
（页头 + favicon）；全站恒挂密级标签「机密 CONFIDENTIAL」。核心是把「异常收容机构」写成
一个**公文系统**：恐怖感来自「整洁」，不来自装饰。

当前共 124 页：12 个主页面 + 9 份对象案卷 + 103 个职员卷宗页（31 人；口述 26 份、行动报告与叙述记录各 23 份，其余按「没有访问权限」处理）。

## 视觉方向
深色终端 / 机密档案风：近黑底、冷白字、印章红点缀、等宽字段、密级标签、涂抹条（██）。
克制、整洁、公文腔；不做花哨特效，不做苹果式极简，不做广告风。
职员卷宗另叠一层**牛皮纸**质感（老档案夹在深色系统里的反差），仅 `staff-*` 页使用。

## 设计令牌（Token）
唯一事实源：`theme.css` 顶部的 `:root`。

**主站（深色）**
- 主色 / 印章红：`#e5484d`；链接与焦点：`#7db4ff`
- 背景：`#0e1116`；表面：`#171c23`；次级表面：`#1b2129`；侧栏：`#12161c`
- 正文：`#e8ebef`；次级文字：`#98a1ad`；边框：`#2a313a`
- 涂抹条：`#3a424e`
- 字号/字体：正文 `ui-sans-serif / PingFang SC`；标题 `ui-serif / Songti SC`；字段与编号 `ui-monospace`

**职员卷宗（牛皮纸层，`staff-*` 页）**
- 纸：`--paper #d8c6a3`；浅纸：`--paper-light #e8dcc1`
- 墨：`--paper-ink #33281b`；次级墨：`--paper-ink-soft #6d5b44`
- 纸纹线：`--paper-line #b29a73`；印泥：`--paper-stamp #9c2f26`

## 共享壳层
- 顶部栏：GACC 徽章 + 中英双行站名 + 密级标签；运行时再由 `sound.js` 注入「环境音」开关
- 侧栏导航，四组：总览（首页 / 收容分级 / 沿革）、机构（总署 / 安全部门 / 情报局 / 科研部 /
  安全委员会）、阵列（机动特遣队 / 制式装备）、档案（对象档案 / 职员档案）
- 页脚：会训四句 + 落款「GACC 档案库 · 仅供查阅」
- 每页：skip-link、语义 landmark（header/nav/main/footer）、徽章作为 favicon

**壳层没有模板引擎，是逐页复制的。** 页头（含侧栏）与页脚在三类页面之间逐字节相同，
仅 `aria-current="page"` 不同。新增页面必须整段复制壳层——`tools/new-staff.py` 直接从
`staff.html` 抽取，保证不会走样。

## 页面
| 文件 | 说明 |
|---|---|
| `index.html` | 首页目录（唯一入口，`data-entry="true"`），四区卡片 + 组织架构图 |
| `classification.html` | 总览 · 收容分级：稳态侵蚀等级 0–5 + 第二轴认知状态 |
| `history.html` | 总览 · 沿革：1888 至今的收敛史、派系分化、会训 |
| `command.html` | 机构 · GACC 总署：终审、任免、继任、轮值表 |
| `security.html` | 机构 · 安全部门：巡逻/押送/失控处置/高危守备 + 核安保岗 |
| `intelligence.html` | 机构 · 情报局（摩涅莫绪涅之眼）：监测、博弈、档案规制、解析组、白噪音组、观察站 |
| `research.html` | 机构 · 科研部（图特密藏所）：溯源解析、收容优化、战备研发 |
| `ethics.html` | 机构 · 安全委员会：常设三人 + 空椅子 + 临时庭 |
| `taskforce.html` | 阵列 · 机动特遣队：破城者-1/最终否决-4/焚化者-7/肃清之殛-3/神圣裁决-2 + 指挥链 |
| `equipment.html` | 阵列 · 制式装备：单兵装具 |
| `objects.html` | 档案 · 对象档案（选编六份 + 补遗三份的目录与前缀规则） |
| `obj-*.html` | 九份对象案卷子页，每份一页，含上下案卷翻页（首末页降级为空 span） |
| `staff.html` | 档案 · 职员档案目录，卡片按 GACC-P 编号排序 |
| `staff-<slug>.html` | 职员主档：证件照 + 八字段 + 经历档案 + 备注 + 两处盖章 |
| `staff-<slug>-oral.html` | 个人口述档案（本人口述 · 原文照录） |
| `staff-<slug>-record.html` | 个人行动报告叙述记录（本人叙述 · 原文照录），从行动报告进入 |
| `staff-<slug>-action.html` | 行动报告（OP 式五段：概要/过程/战果/评估/后续），末尾链到叙述记录 |

对象案卷的六个字段：案号、等级、形态、现场、处置、记录。案号前缀表示**建档单位**：
`SEC` 安全部门、`GACC` 总署、`INT` 情报局、`ETH` 安全委员会。

## 撰写口径（重要）
档案是**人事档案**，不是人设表。经历档案只写职务沿革、事件、处置与结论；
**不写外貌、不列装具清单、不写家常细节**（口味、穿着、家庭琐事一律不进档）。
人物性格、心理评估、行为倾向写进「备注」，一条一句，不铺陈。
材料的详略由文书性质决定，不由设定表的丰富程度决定。

## 职员卷宗规范
- 编号 `GACC-P-0NN`，连续，与 `staff.html` 卡片顺序一致
- 页面 id 统一 `data-page-id="staff"`，因此全站共用 `bgm-staff.mp3`
- 印章 `sealArc<Key>` / `sealArcOral<Key>` / `sealArcRec<Key>`；行动报告页固定用 `sealArcAct`
- 字段缺失时的写法：`<span class="no-access">⚠️ 没有访问权限</span>`
  （只用于单字段遮蔽；整份行动报告缺失时才用它替代「行动报告」整行）
- 四个子页之间必须双向可达：主档 ↔ 口述、主档 ↔ 行动、行动 ↔ 叙述记录
- 缺材料时不硬凑：没有口述材料就不出「个人口述档案」链接；没有行动材料就把「行动报告」整行写成
  `<span class="no-access">⚠️ 没有访问权限</span>`，且不建 action / record 页

## 状态与交互
- 全站静态多页导航，无运行时依赖、无表单、无后台。
- `sound.js`：按 `body[data-page-id]` 调度 `assets/audio/bgm-<id>.mp3`；进页尝试自动播放，
  被浏览器策略拦截时挂首次点击/触摸兜底；并向顶栏注入「环境音」开关。
- `guard.js`：拦截右键、Ctrl/Cmd+S/U/C/X/P/A、图片拖拽、双击选词，带提示气泡。
  **这是威慑，不是防护**——源码与内容仍可被直接下载，注释里已写明。
- `staff.html` 已不再是「即将开放」占位页（旧版 DESIGN 的 `data-state="empty"` 描述作废）。

## 新增职员档案
1. 复制 `tools/dossiers/noah.json` 为 `tools/dossiers/<slug>.json`，按其结构填写
   （`record` / `action` 可先留占位）。
2. 生成四页并登记目录卡片：
   ```bash
   python3 tools/new-staff.py --data tools/dossiers/<slug>.json
   ```
   - 只补部分页面：`--parts action,record`（跳过已存在的主档与口述页）
   - 不动 `staff.html`：`--no-card`
   - 覆盖已有页面：`--force`
   - 数据里写 `"action_report": "denied"` 即挂「没有访问权限」；不写 `oral` 段即不出与述档案链接
   - 口述页的标题/表头可用 `oral_meta` 覆盖（例如讯问录像摘录 `head_label: 本人讯问记录`）
3. 跑一遍全站校验：`python3 tools/validate.py`（内链、壳层一致性、四件套、编号唯一、标签配对）
4. 需要证件照时放到 `assets/staff-<slug>.png`，缺失则自动用 `assets/staff-unknown.png`（问号人型）。

## 资产与来源
- 徽章：`assets/logo.png`
- 示意图 11 张：`assets/*.jpg`
- 职员照片 16 张（含 1 张「问号人型」占位）：`assets/staff-*`
- 背景音乐 12 首（每页一首）+ 点击音 1 个：`assets/audio/`
- 源文本：9 篇 .docx（由腾讯文档世界观资料导出）
