# MineSweeper Tetris / MineSweeper Rush 源码整理仓库

本仓库是 Steam 游戏 **MineSweeper Tetris** 与 **MineSweeper Rush** 的源码分析整理版本，保留原作者 `ax_pokl` 的纯手工编写源码与上游历史，并逐步清理与编译无关的内容。原始代码逻辑不做任何修改。

## 1. 原仓库和游戏的位置

- 上游原仓库：<https://github.com/axpokl/MineSweeperTetris>
- 主仓库（保留上游历史，便于溯源）：<https://github.com/yzc3582/MineSweeperTetris-Analysis>
- 外层工作区：<https://github.com/yzc3582/MineSweeperTetris-Analysis-Outer>
- 瘦身仓库（清除上游历史，便于快速完整克隆）：<https://github.com/yzc3582/MineSweeperTetris-Analysis-Silm>
- 额外素材仓库（演示视频、Steam 商店图片等，不参与编译；从清理前历史恢复）：<https://github.com/yzc3582/MineSweeperTetris-Analysis-Extra-Assets>
- Steam 游戏页面：
  - MineSweeper Tetris（app `2204230`）：<https://store.steampowered.com/app/2204230/>
  - MineSweeper Rush（app `3665840`）：<https://store.steampowered.com/app/3665840/>
- 仓库内可执行文件/构建目录：
  - `release32/MineSweeperRush.exe`、`release64/MineSweeperRush.exe`：上游构建的 32/64 位可执行文件及运行时文件；
  - `Output/Win32/Release/`、`Output/x64/Release/`：Visual Studio 工程输出目录（`MineSweeperRush.exe`、`data.cab`、Steam DLL/`steam_appid.txt`）。

## 2. 游戏玩法

游戏将**扫雷**与**俄罗斯方块**结合：扫雷盘面会随时间不断从上方增长，玩家需要像扫雷一样挖开方块并标记地雷，同时像俄罗斯方块一样完成整行消除。玩法说明整理自仓库内 `description.txt`、`help.txt`、`guide.txt`、`guide_.txt` 与游戏内帮助/教程界面：

- 左键点击普通方块或问号方块：开启方块，不会开启旗帜；数字表示周围 8 格中的地雷数，若开启的是地雷则该地雷被标记为旗帜并触发惩罚。
- 右键点击普通方块：标记为问号；右键点击问号方块：取消问号标记。
- 点击数字可智能批处理：周围方块数 = 数字时标记为旗帜；旗帜数 = 数字时开启剩余方块；标记数（含问号）= 数字时开启剩余方块、取消问号，且开启到的地雷自动标记为旗帜。
- 一行所有地雷已标记为旗帜，或一行所有非地雷方块已开启：该行清除，得 1 分。
- 踩雷不会立即结束：顶部添加 2 行，地雷标记为旗帜；每秒添加 `(等级 / 5) + 1` 个固定方块，固定方块填满顶部一行后该行变为可点击方块。
- 行数 < 4 时触发 Rush：添加 4 行、得 4 分，连续 Rush 可额外得 1 至 4 分；得分 ≥ `(等级 + 1) × (等级 + 1)` 时等级提升。
- 标准模式：`1` 初级（12×20，初始 12 行，每行 2 雷）、`2` 中级（16×24，初始 16 行，每行 3 雷）、`3` 高级（32×32，初始 24 行，每行 6 雷）；可用方向键、PageUp/PageDown、`+`/`-` 自定义盘面。
- 常用快捷键：`N` 新游戏、`Space` 暂停、`U` 加行、`H`/`F1` 帮助、`B`/`F2` 关于、`E`/`F3` 设置、`T`/`F4` 排行榜、`S`/`F5` 音效、`M`/`F6` 音乐、`G`/`F7` 拖动、`R`/`F8` 统计、`K`/`F11` 皮肤、`P`/`F12` 截图、`Q`/`ESC` 退出。
- 设置项：音效/音乐开关、拖动（无拖动/无数字/拖动数字/拖动全部）、缩放（自动/最大化/倍率可调）、皮肤（明亮/黑暗/Minecraft/冰霜/丛林/岩浆）、动画/光标开关与统计（累计/详情）。
- Steam 功能：26 项成就、三种标准模式排行榜、截图、云存档、多语言本地化（`data/lan/`）；详见 `guide.txt`、`guide_.txt`、`achievement.txt`、`MineSweeperRush 更新.txt`。

## 3. 编译方法

### 3.1 依赖与工具链

- **Visual Studio 2022**（平台工具集 `v143`）与 Windows 10 SDK，使用 `MineSweeperRush.sln` / `MineSweeperRush.vcxproj`。
- **MinGW-w64**（32 位与 64 位 g++、windres），使用根目录 `make.bat`。仓库中的 `mingw32`、`mingw64` 是 Git symlink，指向作者机器的 `G:/Program Files/mingw` 与 `G:/Program Files/mingw64`；在 Windows 未启用 symlink 时可能被检出为内容为路径的普通文本文件，需要自行准备对应工具链。
- **Steamworks 依赖（已清理）**：源码 `steam.h` 包含 `steam/steam_api.h`；工程链接 `steam_api.lib`（Win32）/ `steam_api64.lib`（x64）并复制 `steam_api.dll`/`steam_api64.dll`。这些 Valve 专有文件（`steam/`、`sdk/`、根目录 `steam_api*.lib`/`.dll`、`minizip/release32/steam_api.dll`）已按版权/许可原因从仓库清理，不随仓库分发；编译前需自行从 Steamworks 官方 SDK 获取并按原路径补齐（`steam/` 头文件目录、根目录对应 `.lib`/`.dll`）；使用 `steam*.bat` 打包脚本时也需自行补齐 `sdk/`。
- 运行时依赖：`data.cab`、`steam_appid.txt`、`steam_api*.dll` 与可执行文件位于同一目录；`data.cab` 由 `data/` 经 `gencab/gencab.ps1` 生成。
- 链接库：`msimg32`、`winmm`、`gdiplus`、`setupapi`（以及上述 Steam 库）。

### 3.2 Visual Studio 编译步骤

1. 用 Visual Studio 2022 打开 `MineSweeperRush.sln`（或直接打开 `MineSweeperRush.vcxproj`）。
2. 选择配置 `Debug|Win32`、`Release|Win32`、`Debug|x64` 或 `Release|x64`。
3. 构建项目；资源文件使用 `icon_vs.rc`，生成的输出位于 `Output\$(Platform)\$(Configuration)\`，中间文件位于 `Temp\$(Platform)\$(Configuration)\`。
4. 后置事件会自动把 `steam_api.dll`/`steam_api64.dll`、`steam_appid.txt`、`data.cab` 复制到输出目录。
5. 命令行等价示例（需已安装 Visual Studio 2022 生成工具）：

   ```bat
   msbuild MineSweeperRush.sln /p:Configuration=Release /p:Platform=x64
   ```

### 3.3 MinGW 编译步骤

在仓库根目录执行 `make.bat` 会调用 `mingw32\bin`/`mingw64\bin` 的 `windres` 与 `g++`，生成 32/64 位程序并打包到 `release32/`、`release64/`。**注意**：`make.bat` 会删除并重建 `release32/`、`release64/`，覆盖 `version.h`，重新生成 `icon_.rc`、`icon32.res`、`icon64.res`，最后还会启动 `test/` 下的程序；不希望改动上游构建时，请在临时分支/临时副本中执行，或手工执行其中的 `windres`/`g++` 命令并输出到临时目录。

`make.bat` 的核心编译命令（原文摘录）：

```bat
mingw32\bin\g++ -Wall -static -Os -s -flto=auto -fno-exceptions -fno-strict-aliasing -save-temps block.cpp board.cpp cab.cpp disp.cpp lan.cpp reg.cpp sound.cpp steam.cpp window.cpp main.cpp icon32.res -o MineSweeperRush_32.exe -lwinmm -lgdiplus -lgdi32 -lmsimg32 -lsteam_api -lsetupapi -mwindows
mingw64\bin\g++ -Wall -static -Os -s -flto=auto -fno-exceptions -fno-strict-aliasing -save-temps block.cpp board.cpp cab.cpp disp.cpp lan.cpp reg.cpp sound.cpp steam.cpp window.cpp main.cpp icon64.res -o MineSweeperRush_64.exe -lwinmm -lgdiplus -lgdi32 -lmsimg32 -lsteam_api -lsetupapi -mwindows
```

### 3.4 产物位置

- Visual Studio：`Output\Win32\Debug\`、`Output\Win32\Release\`、`Output\x64\Debug\`、`Output\x64\Release\`；
- MinGW / `make.bat`：`release32\MineSweeperRush.exe`、`release64\MineSweeperRush.exe`（并复制 `data.cab` 与 Steam 运行时文件）；
- 中间文件：`Temp\Win32\...`、`Temp\x64\...` 以及 MinGW 生成的 `*.o`、`*.s`、`*.ii`、`*.out`。

### 3.5 清理方法

- 可安全清理的构建中间产物：`Temp\`、`.vs\` 缓存、MinGW 生成的 `*.o`/`*.s`/`*.ii`/`*.out` 以及临时可执行文件（重新编译会再生成）。
- **不要删除**源码、头文件、资源文件、`data/`、`data.cab`、`gencab/`、`mingw32`/`mingw64` 链接文件、`release32/`、`release64/`。`release32/`、`release64/` 是上游构建产物，不能用清理命令或 `make.bat` 误删/覆盖。
- 若按本仓库的清理规则执行，已清理路径记录在 `.gitignore` 与 Git 历史中，详细分类见 `AI/classification.md`。

## 4. 仓库文件用途

> 下表描述当前仓库状态；每轮清理后会同步移除已删除条目。

### 4.1 源码与工程

| 文件/目录 | 用途 |
| --- | --- |
| `main.cpp` | 程序入口与主流程 |
| `window.cpp`、`window.h` | 窗口、菜单、绘制与交互逻辑 |
| `board.cpp`、`board.h` | 棋盘/盘面逻辑与消行、计分 |
| `block.cpp`、`block.h` | 方块/格子数据与渲染辅助 |
| `disp.cpp`、`disp.h`、`disp_.h` | GDI+/图形绘制封装与旧头文件 |
| `sound.cpp`、`sound.h` | 音效与 MIDI 音乐播放 |
| `lan.cpp`、`lan.h` | 本地化语言文件加载（`data/lan/`） |
| `reg.cpp`、`reg.h` | Windows 注册表存档读写 |
| `cab.cpp`、`cab.h` | 解压/加载 `data.cab` 运行时资源 |
| `steam.cpp`、`steam.h` | 游戏自身的 Steam 成就/排行榜/统计逻辑（保留源码；其包含的 Valve 头文件属外部依赖） |
| `version.h` | 版本日期字符串 |
| `MineSweeperRush.sln` | Visual Studio 解决方案 |
| `MineSweeperRush.vcxproj`、`MineSweeperRush.vcxproj.filters` | Visual Studio 工程与筛选器配置 |
| `MineSweeperRush.vcxproj.user` | 调试器工作目录（`Output\...`）配置 |
| `make.bat` | 原作者 MinGW 32/64 位构建与测试脚本 |
| `format.bat` | 原作者 astyle 代码格式化脚本 |
| `steam.bat`、`steambuild.bat`、`steambuild_test.bat` | 原作者 Steam 启动与打包脚本（保留） |
| `mingw32`、`mingw64` | 指向 MinGW 工具链目录的 Git symlink 文件 |
| `icon.rc`、`icon_vs.rc` | 图标与版本资源脚本（资源编译源文件） |
| `MineSweeperRush.ico`、`MineSweeperRush_old.ico`、`icon/` | 图标文件与图标源图素材 |
| `appid.txt`、`steam_appid.txt` | Steam appid 记录与本地测试用 appid（`3665840`） |
| `data/` | 运行时资源源目录（`lan/`、`mid/`、`png/`、`wav/`） |
| `data.cab` | 打包后的运行时资源，游戏运行必需 |
| `gencab/` | 原作者将 `data/` 打包成 `data.cab` 的 PowerShell 脚本与工作目录 |
| `release32/`、`release64/` | 上游 32/64 位构建产物（强制保留） |
| `Output/` | Visual Studio 构建输出目录（保留的上游构建输出） |
| `minizip/` | 作者旧实验性 minizip-ng 打包方案残留：`lan.cpp`、`lan.zip`、`make.bat`、`release32/`（作者旧代码/旧构建，保留；第三方头文件与库已清理） |

### 4.2 文档、素材、测试与缓存

| 文件/目录 | 用途 |
| --- | --- |
| `LICENSE` | GNU GPL v3 许可证 |
| `.gitattributes` | Git 文本换行自动检测属性 |
| `readme.txt` | 上游仓库简介与 Steam 页面链接 |
| `help.txt` | 游戏内帮助（中文规则与按键说明） |
| `guide.txt`、`guide_.txt` | MineSweeper Tetris / Rush 全成就指南（英文） |
| `about.txt`、`description.txt` | 游戏简介与商店介绍文案 |
| `achievement.txt` | 成就设计草稿 |
| `MineSweeperRush 更新.txt` | 版本更新说明/公告草稿 |
| `note.txt`、`bugrepair.txt` | 原作者开发备忘、待办与修改记录（保留） |
| `steamapi.txt` | Steam API 使用记录 |
| `去版权清单.txt` | 去版权替换清单与文件清单 |
| `自动扫雷程序研究进展.pdf` | 自动扫雷研究资料（非编译内容，保留） |
| `time.xlsx` | 作者时间/计划表格（归属不确定，保留） |
| `minecraft.png` | 杂项素材（归属不确定，保留） |
| `display.pp` | 原作者 Pascal Display 单元源码（文件头：Copyright 2014，更新时间 2017-12-07；类似 Free Pascal `Graph` 单元，使用 GDI+ 创建窗口/绘图/播放音频/输入事件；保留历史源码） |
| `disp.dll` | 由 `display.pp` 编译的旧 Pascal Display 运行时 DLL；当前 VS/MinGW 工程已改用 `disp.cpp/h` 不再引用，但 `back_pascal_c/make.bat` 等旧脚本/历史构建提及，按保守原则保留 |
| `back_pascal_c/` | 作者早期 C/Pascal 风格源码备份（保留） |
| `language/` | 作者本地化/商店页面生成脚本与翻译结果（含作者脚本，保留） |
| `ach/`、`icon/` | 成就与图标源图素材 |
| `.trash/` | 半清理保留区：保存原作者自创但较次要的脚本/测试（保持原相对路径；详见 `.trash/README.md`） |
| `README.md` | 本说明文件 |
| `.gitignore` | 记录已清理路径及本地产物的忽略规则 |
| `AI/` | AI 工作目录，详见 `AI/README.md`：分类清单、TODO、同步脚本、状态文件、测试记录与本地 `.gitignore` |

