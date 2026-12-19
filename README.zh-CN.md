# Online Explorer

[![English](https://img.shields.io/badge/English-lightgrey)](https://github.com/eleksbai/online-explorer/blob/main/README.md)
[![简体中文](https://img.shields.io/badge/简体中文-blue)](https://github.com/eleksbai/online-explorer/blob/main/README.zh-CN.md)

**在浏览器里浏览、预览、编辑本地文件 —— `python -m http.server` 的增强版。**

[![PyPI version](https://img.shields.io/pypi/v/online-explorer.svg)](https://pypi.org/project/online-explorer/)
[![Python versions](https://img.shields.io/pypi/pyversions/online-explorer.svg)](https://pypi.org/project/online-explorer/)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](LICENSE)

一条命令把任意目录（支持同时挂载多个目录）变成一个漂亮的 Web 文件管理器：
左侧目录树、右侧文件预览，URL 与文件路径一一对应，支持常用格式的在线预览、
文件属性查看、可选的在线编辑、上传、重命名与删除。

默认只读，默认监听 `0.0.0.0:8000`（与 `python -m http.server` 一致）；只想自己用时可加 `-H 127.0.0.1`，对外共享时建议加 `--password`。

---

## 功能特性

- **多目录挂载**：一次启动可挂载多个目录，页面顶部一键切换。
- **文件目录树**：懒加载树形导航，支持过滤与全局文件名搜索（`Enter`）。
- **全文内容搜索**：`/api/grep` 与 MCP 的 `grep` 工具可递归搜索文件内容（正则或字面量）。`mode=fast`（默认）直接由 ripgrep 输出命中行，对纯 ASCII 关键字以及 UTF-8、带 BOM 的 UTF-16 文件结果完全准确；`mode=strict` 保证不漏——ripgrep 只依据 BOM 判断编码，因此对无 BOM 的历史编码文件（gbk/gb18030、big5、shift_jis、euc_kr、latin-1）搜索含非 ASCII 字符的关键字会漏掉，严格模式下这类关键字改由内置遍历完成，纯 ASCII 关键字则只让引擎列出候选文件。可用 `OE_GREP_MODE` 修改默认值。浏览器侧栏搜索框有「文件名 / 内容」两个标签：内容搜索按文件分组列出命中行，结果头部可切换「快速 / 精确」，点击命中行会打开文件并滚动定位、高亮那一行（大文件会自动向前加载到该行）。
- **可调侧栏与移动端适配**：桌面端拖动侧栏右边缘即可调整宽度（双击恢复默认，宽度会被记住）；窄屏自动切换为抽屉式导航，默认收起，点击遮罩或按 `Esc` 收起，进入目录后自动关闭。
- **URL 即路径**：当前文件路径直接体现在地址栏（`/r/<root>/<path>`），可直接分享或收藏，刷新后原地恢复。
- **丰富的预览**：图片、视频、音频、PDF、Markdown、HTML、CSV、JSON、代码/文本、SVG 等。
- **大文件分片预览**：代码/纯文本超过 2 MB 时先加载前 2000 行，滚动到底部继续加载，行号连续；文件变化后继续加载会提示刷新，避免新旧内容混在一起。
- **文件属性面板**：点击 ⓘ 查看大小、MIME、权限、时间，挂载内相对路径可一键复制；图片显示长宽、格式、宽高比；文本显示编码、行数、字符数。
- **在线编辑（默认关闭）**：代码/文本预览与编辑器默认显示行号（点击行号栏可隐藏）、编辑按钮可再次点击退出（未保存时询问是否保存）、`Ctrl+S` 保存、磁盘文件被外部修改时冲突检测（409）。
- **新建文件夹（默认关闭）**：在目录工具栏点击「新建文件夹」并输入名称即可在当前目录下创建；依赖 `--edit`，名称校验与重命名一致，重名返回 409 冲突。
- **重命名（默认关闭）**：在工具栏、目录列表行或属性面板中直接重命名文件与文件夹；依赖 `--edit`，重名会返回 409 冲突提示。
- **删除（默认关闭）**：在工具栏、目录列表行或属性面板中删除文件与文件夹（文件夹会连同内容一并删除）；依赖 `--edit`，操作前会二次确认。
- **上传（默认关闭）**：按钮上传、拖拽上传、剪贴板粘贴图片上传（粘贴的图片会存入当前浏览的目录，命名为 `pasted-<时间戳>.<扩展名>`；剪贴板带有真实文件名时保留原名），支持整个文件夹（保留目录结构）；同名文件覆盖前会二次确认。
- **忽略路径**：`--ignore` 会把匹配的文件或目录从目录树、列表与搜索结果中隐藏；支持通配符，可重复传参或用逗号分隔（如 `--ignore node_modules --ignore '*.log'`）；被忽略的路径无法访问、上传、重命名或删除。
- **网格视图与缩略图**：目录可在工具栏一键切换列表 / 网格，选择会被记住。图片条目显示真正的缩略图，视频条目显示**首帧**（右下角带播放标记）；缩略图的尺寸与质量由服务端固定（单一档位，图片用 Pillow、视频用 `ffmpeg`），因此磁贴密度滑杆只是缩放同一份字节，不会重新请求；又因为网格会把磁贴拉伸填满整行，滑杆调的其实是**列数**，它的上下限和初始值都按目录当前的实际可用宽度量出来，每一档都是一套看得见的布局。缩略图分三层缓存——按文件版本 immutable 的浏览器缓存、页面内的元素缓存、以及服务端有上限的内存 LRU，客户端只会为真正缺失的部分发请求；并且**绝不往共享目录里写任何文件**。SVG 由浏览器直接从 `/raw` 栅格化；HEIC/AVIF、超过 25 MB / 4000 万像素的原图，以及没有 `ffmpeg` 的主机上的视频，都退回图标。
- **主题**：浅色 / 深色 / 跟随系统，默认跟随系统；选择会被记住并在首帧前生效，跟随系统时还会随系统的切换同步变化。
- **元数据不需要图像库**：图片尺寸仍由内置的头部解析器完成，Pillow 只用于上面的网格缩略图。视频首帧通过调用主机的 `ffmpeg` 可执行文件生成——启动时探测一次，绝不通过 pip 安装；没有 `ffmpeg` 时视频就保留图标。
- **可选访问口令（默认关闭）**：`--password` 开启后，访问任何文件或接口都必须先输入口令；口令通过浏览器会话 Cookie 保持，关闭浏览器即失效，页面右上可随时「锁定」。
- **宽松模式（可选）**：加 `--public-files` 后，`/raw/<root>/<文件>` 这种直接指向文件叶子节点的链接无需口令即可访问，方便第三方工具或接口按 URL 拉取文件；目录浏览、JSON API、属性、文本预览等仍然需要口令。
- **安全**：路径穿越防护（`..`、绝对路径、盘符、NTFS 数据流、指向外部的符号链接/junction）、默认不向浏览器暴露挂载目录与文件的绝对路径、可选访问口令、HTML 使用沙箱 iframe 预览。

## 安装

需要 Python 3.10+。

```bash
# 推荐：作为独立的命令行工具安装
uv tool install online-explorer

# 或者
pipx install online-explorer

# 或者安装到当前环境
pip install online-explorer
```

## 快速开始

```bash
# 展示当前目录（默认 http://127.0.0.1:8000，局域网也可访问）
online-explorer

# 只允许本机访问
online-explorer -H 127.0.0.1

# 指定端口
online-explorer -p 8080

# 同时挂载多个目录：第一个为默认打开的根目录
online-explorer ./docs ./assets ~/notes

# 开启在线编辑、新建文件夹、上传与删除
online-explorer . --edit

# 隐藏目录树、列表与搜索中的干扰项（可重复传参或逗号分隔）
online-explorer . --ignore node_modules --ignore '*.log'

# 设置访问口令（推荐在局域网共享时使用）
online-explorer . -P my-secret

# 不带值时会安全地提示输入口令（不会进入 shell 历史）
online-explorer . --password

# 宽松模式：保留口令保护，但 /raw 下的直接文件链接无需登录（便于第三方接口拉取）
online-explorer . --password --public-files

# 也可以用模块方式运行
python -m online_explorer .
```

启动后终端会打印每个根目录的访问地址：

```
  Online Explorer v0.1.261205

  Local   http://127.0.0.1:8000
  Network http://192.168.1.10:8000
  Roots
    online-explorer D:\code\online-explorer
    src            D:\code\online-explorer\src
  Edit    enabled   Upload enabled
  Auth    password required
  Press Ctrl+C to stop.
```

## 命令行参数

| 参数 | 说明 |
| --- | --- |
| `DIR ...` | 要展示的目录，可多个；为空时使用当前目录；第一个作为默认根目录 |
| `-p, --port PORT` | 监听端口，默认 `8000` |
| `-H, --host HOST` | 绑定地址，默认 `0.0.0.0`（所有网卡，与 `python -m http.server` 一致）；`127.0.0.1` 仅本机可访问 |
| `-E, --edit` | 允许在浏览器中编辑文本文件、新建文件夹、上传、重命名与删除文件（默认关闭） |
| `--ignore PATTERN` | 在目录树、列表与搜索中隐藏匹配的文件与目录；可重复传参或用逗号分隔多个通配符（如 `node_modules`、`*.log`） |
| `-P, --password [PASSWORD]` | 开启访问口令；省略取值时会安全地提示输入（建议这样使用，避免口令进入 shell 历史） |
| `--public-files` | 宽松模式：即使开启了口令，`/raw/<root>/<文件>` 直链仍可直接访问（无需登录），方便第三方接口调用；目录浏览与 API 仍需口令 |
| `--absolute` | 向浏览器下发挂载目录与文件的绝对路径（默认隐藏，只提供相对路径） |
| `-v, --verbose` | 把应用自身的事件以 DEBUG 级别打到 stderr（缩略图被拒、搜索后端回退等）；缩略图生成失败这类 warning 不加此开关也会输出。始终不写日志文件 |
| `-V, --version` | 显示版本号 |

## 支持预览的格式

| 类型 | 格式 | 预览方式 |
| --- | --- | --- |
| 图片 | PNG、JPEG、GIF、WebP、BMP、ICO、SVG、AVIF | 原图展示，点击切换「适应窗口 / 原始大小」 |
| 视频 | MP4、WebM、MOV、M4V、OGV 等 | 浏览器原生播放器（支持 Range 拖动） |
| 音频 | MP3、WAV、OGG、FLAC、M4A、AAC 等 | 浏览器原生播放器 |
| PDF | PDF | 浏览器内置 PDF 阅读器 |
| Markdown | `.md` `.markdown` `.mdx` | 渲染预览 / 源码切换，相对图片与链接可用 |
| 网页 | `.html` `.htm` | 沙箱 iframe 预览 / 源码切换 |
| 表格 | `.csv` `.tsv` | 表格渲染 / 原始文本切换 |
| JSON | `.json` `.jsonc` `.geojson` | 格式化高亮 / 原始内容切换 |
| 代码 | Python、JavaScript、TypeScript、Go、Rust、Java、C/C++、Shell、SQL、YAML、TOML 等 | 行号 + 语法高亮；超过 2 MB 后按 2000 行分片，滚动加载 |
| 其他 | 任意文件 | 属性查看 + 下载 |

> 视频/音频能否播放取决于浏览器的编解码支持；Office 文档、压缩包、字体等以「下载」方式提供。

## 界面

- **左侧**：根目录切换、文件树、实时过滤与全局搜索；侧栏宽度可拖动调整，窄屏下自动变为可收起的抽屉。
- **右侧**：带「名称 / 大小 / 修改时间」列标题的目录列表，以及文件预览 / 编辑器，顶部面包屑与操作按钮（新建文件夹、上传、下载、复制内容、编辑、重命名、删除、属性、复制链接、刷新）。列表默认占满整个内容区；单击条目会在右侧预览面板中查看（宽度可拖动、`Esc` 关闭），双击才打开。
- **文件属性**：工具栏 ⓘ（目录行与预览面板标题栏上同样有）打开右侧抽屉，每条路径都带复制按钮；图片会显示缩略图与尺寸信息；绝对路径默认不展示，启动时加 `--absolute` 才会出现。
- **页面标题**：浏览器标签显示当前相对路径（如 `src/online_explorer/static`），位于根目录时显示 `Online Explorer`。

### 快捷键

| 快捷键 | 功能 |
| --- | --- |
| `/` | 聚焦搜索框 |
| `Enter`（搜索框内） | 全局搜索 |
| `Esc` | 关闭属性面板 / 退出搜索 / 取消编辑 / 关闭预览面板；移动端优先收起侧栏抽屉 |
| `Ctrl/Cmd + S` | 保存编辑中的文件 |
| `Ctrl/Cmd + B` | 折叠 / 展开左侧栏 |
| `Ctrl/Cmd + V` | 将剪贴板中的图片上传到当前目录（需 `--edit`） |

## 缓存与带宽

适用于带宽有限或高延迟的网络，所有缓存都可在文件变化后自动失效：

- **页面外壳**：`index.html` 使用 `no-store`，每次加载都是最新的。
- **前端静态资源**：`style.css`、`app.js` 等 URL 带内容指纹（`?v=...`），响应为一年期 `immutable` 缓存；文件变化后指纹自动更新，升级后不会继续使用旧脚本。
- **文件预览/媒体**：图片、视频、PDF 等的 URL 带 `?v=<mtime>`，同一个版本不会重复传输；服务端文件被修改后，刷新会得到新 URL，从而强制重新下载。不带版本参数直接访问时按 `no-cache` 处理。
- **目录列表、属性、文本、搜索**：响应带 `ETag` 与 `no-cache`，内容未变时服务端返回 `304 Not Modified`，只传头部不传正文。
- **大文件文本**：超过 2 MB 的代码/纯文本按 2000 行（或 512 KB）分片请求，只传当前可见范围；请求携带文件 mtime，文件在浏览过程中变化会返回 `409`，不会把新旧内容拼接在一起。
- **网格缩略图**：一个条目一个请求，直接写在 `<img>` 上——前端没有队列、定时器和重试。并发由服务端负责：超出 4 个图片、2 个视频的解码额度后，请求会进入一个公平队列，有额度就立即响应，因此图片目录只是慢一点，不会出现加载失败的图标；而且等待不占用工作线程，其余接口不受影响。`503` 只在队列耗尽等待预算（图片 30 s、视频帧 180 s）时才作为兜底返回；`4xx` 是最终结果，保留文件图标。
- 服务端支持 `If-None-Match` 与 `If-Modified-Since`；视频等 Range 请求不受影响。

因此，正常刷新只会拉取发生变化的内容，其余请求由浏览器缓存或 304 响应完成；外部修改文件后，刷新页面或重新进入目录即可看到最新内容。

## 安全说明

- 默认监听 `0.0.0.0`，同一局域网内能访问该端口的人都可以浏览共享目录；开启 `--edit` 后还可以修改或删除文件。只在可信网络中使用，并建议加上 `--password`。
- 接口默认只返回相对路径：`/api/roots` 与 `/api/stat` 不会泄露挂载目录在磁盘上的绝对路径，错误信息中的路径也会替换为 `/r/<root>/...`；确需查看时加 `--absolute`。
- 只想本机使用时加 `-H 127.0.0.1`。首次在 Windows 上绑定 `0.0.0.0` 时，系统防火墙可能弹窗询问，允许后才能从其他设备访问。
- 所有路径都会解析并校验必须位于挂载目录内，阻止 `..`、绝对路径、Windows 盘符与 NTFS 数据流等穿越方式；指向挂载目录外部的符号链接 / Windows junction 不会出现在列表与搜索结果中，访问也会被拒绝。
- 口令保护覆盖全部 `/api/*` 与 `/raw/*` 请求（包括图片、视频等静态内容），未登录时页面只加载登录屏；登录成功后服务端签发随机令牌，写入 `HttpOnly`、`SameSite=Strict` 的**会话 Cookie**，关闭浏览器即失效，服务端默认 12 小时后也会强制失效。
- 加 `--public-files` 后 `/raw/<root>/<文件>` 直链无需口令：知道确切 URL 的任何人都可以下载该文件。目录、不存在的路径、未知根目录以及被 `--ignore` 隐藏的文件仍然保持口令保护，因此隐藏文件不会因为状态码差异而暴露；使用该模式前请确认共享目录中不包含敏感文件。
- 口令以明文比较、内存存储，不做加密：它只用于阻止随意的访问者，不应替代 HTTPS 与真正的身份认证系统。登录失败会附加固定延迟以减缓猜测。
- HTML 文件在预览时运行在 `sandbox` iframe 中；直接打开 `/raw/...` 地址则与 `python -m http.server` 行为一致。
- 全文搜索（`/api/grep`）优先用**随包内置的 ripgrep**（wheel 里带了官方 `rg` 16.0.0，覆盖 macOS arm64、Windows x86_64、Linux x86_64/aarch64；ripgrep 为 MIT/Unlicense 许可，见 `vendor/ripgrep/`），其次是 `PATH` 上的系统 `ripgrep`/`grep`，最后退回内置的纯 Python 遍历（不得不使用时打印一次警告）。调用二进制时不经过 shell——搜索模式与挂载目录内的路径都作为参数传入——使用前会用 `rg --version` 自检，且每条命中都会重新校验是否越界并套用 `--ignore` 后才返回。设置 `OE_GREP_BACKEND=python` 可强制只用内置遍历。

## Agent 接入（MCP）

Online Explorer 本质上是一套面向目录的 JSON API，因此 AI agent 可以直接调用它，而不必走命令行。仓库根目录的 [`llms.txt`](llms.txt) 是一份机器可读的能力声明（完整的 HTTP API 与 MCP 工具清单），可直接投喂给大模型。

MCP 服务把同一套 API 封装成 stdio 上的工具。先安装可选依赖组，然后既可以连接已在运行的服务，也可以让它在本进程内起一个仅本机可访问的私有实例：

```bash
pip install 'online-explorer[mcp]'

# 远程：连接已在运行的 explorer（可在其他主机上）
online-explorer-mcp --url http://127.0.0.1:8000 [--password 口令]

# 内嵌：在本进程内启动私有实例（一条命令，无需另起服务）
online-explorer-mcp --mount ./docs --mount ./assets --edit
```

共提供 14 个工具：`get_capabilities`、`list_roots`、`list_directory`、`stat_path`、`read_text`、`read_text_chunk`、`search`（按文件名）、`grep`（全文内容搜索）、`get_file_url`，以及（在服务以 `--edit` 启动时的）`save_text`、`write_file`、`make_directory`、`rename`、`delete`。每个工具都接收 `root` 名称与相对挂载点的路径 `path`，并沿用相同的路径安全、`--ignore` 与口令规则。参数、返回值与宿主配置示例见 [`llms.txt`](llms.txt)。

## 开发

项目使用 [uv](https://docs.astral.sh/uv/) 管理依赖：

```bash
uv sync                 # 创建虚拟环境并安装依赖（含 dev 依赖组）
uv run pytest           # 运行测试
uv run python -m online_explorer . --edit
uv build                # 构建 sdist + wheel（版本号取自 git tag）
```

源码直接运行无需安装：`main.py` 会把 `src/` 加进 `sys.path` 并把全部参数转交给 CLI，因此 `python main.py ./docs --edit` 等价于 `online-explorer ./docs --edit`。请用装了依赖的那个解释器——`pip install -e .` 之后 `python3 main.py` 即可，否则建议 `uv run python main.py`。未安装为包时横幅里的版本号会显示 `0.0.0`（hatch-vcs 从分发包元数据读取），并且除非执行过 `uv build` 把内置 ripgrep 解包到 `src/online_explorer/_bin`，全文搜索会退回系统 `rg`/`grep`。

版本号来自 git tag（由 [hatch-vcs](https://github.com/ofek/hatch-vcs) 推导），不需要手工修改 `pyproject.toml`。

目录结构：

```
main.py             # 源码运行入口：python main.py [DIR ...]（转调 cli.main）
src/online_explorer/
├── cli.py          # 命令行入口、启动横幅
├── app.py          # FastAPI 应用工厂、SPA 路由、原始文件响应、会话认证中间件
├── api.py          # JSON API（会话 / 列表 / 属性 / 文本 / 保存 / 新建文件夹 / 重命名 / 删除 / 上传 / 搜索）
├── auth.py         # 口令会话令牌（内存存储、过期与吊销）
├── fs.py           # 目录挂载、路径安全、忽略规则、文件分类、图片尺寸、文本编码
├── logs.py         # 终端日志：一个 stderr handler，`-v` 开 DEBUG，不写文件
├── mcp_server.py   # 将 JSON API 封装为 agent 工具的 MCP 服务（可选依赖组 `mcp`）
├── thumbs.py       # 网格缩略图：服务端固定的档位、内存 LRU（图片用 Pillow，视频用 ffmpeg）
└── static/         # 前端（原生 HTML/CSS/JS，无构建步骤）
tests/              # pytest 测试
```

[`AGENTS.md`](AGENTS.md) 记录了 agent 与贡献者需要遵守的约定。其中最容易被忽略的一条：`static/` 前端与后端 API 由同一个包提供，双方都不需要为对方的版本写兼容分支——接口变了就同一批改完。

## 发布到 PyPI

发布由 GitHub Actions（`.github/workflows/publish.yml`）完成：推送 `v*` tag 后自动跑测试，用 `uv build` 构建，并通过 PyPI 的 Trusted Publishing（OIDC，无需 API Token）上传。

版本号规则：`v<major>.<minor>.<YYMMDD>[.<n>]`，例如 `v0.1.261205`；同一天需要再次发布时追加递增序号（`v0.1.261205.1`）。版本由 hatch-vcs 从 tag 推导，`pyproject.toml` 不保存版本号。

前置条件（只需配置一次）：

1. GitHub 仓库 Settings → Environments 中创建名为 `pypi` 的环境
2. PyPI → 项目 `online-explorer` → Publishing → 添加 pending publisher：
   - Repository：`eleksbai/online-explorer`
   - Workflow name：`publish.yml`
   - Environment name：`pypi`

```bash
# 1. 先把改动提交并推送到 main（tag 必须指向 main 最新提交）
git push

# 2. 打 tag：v<major>.<minor>.<YYMMDD>，例如 v0.1.261205
git tag v0.1.261205

# 3. 推送 tag 触发发布
git push origin v0.1.261205

# 若发错了：在 main 上修好后重新打 tag 递增序号
git tag v0.1.261205.1
git push origin v0.1.261205.1
```

注意：tag 必须指向 main 最新提交且匹配 `v<major>.<minor>.<YYMMDD>[.<n>]`；已上传的版本号不能在 PyPI 上覆盖或复用。

## License

[Apache-2.0](LICENSE)
