# 仓库内容分类清单

> 记录时间：2026-12-14（清理开始前）。分类依据：`MineSweeperRush.sln`、`MineSweeperRush.vcxproj`、`MineSweeperRush.vcxproj.user`、`make.bat`、`format.bat`、源码 `#include` 与运行时路径引用、Git 跟踪情况。
>
> 规则依据：外层工作区 `AGENTS.md` 第 2.3–2.6 节。C = 完整清理（`clean/<类别>`），H = 半清理（`clean/half/<类别>`），K = 保留。

## 1. 完整清理（先全部完成）

| 计划轮次/分支 | 路径 | 文件数 | 约大小 | 依据与用途 | 决定 |
| --- | --- | ---: | ---: | --- | --- |
| C1 `clean/video` | `video/0/*.zip`、`video/0/movie2.mp4`、`video/1/*.zip`、`video/1/out.mp4`、`video/rush/*.mp4` | 11 | 286.7 MB | 演示/宣传视频素材与压缩包，源码与运行时均不引用 | C |
| C2 `clean/storeimage` | `storeimage/` | 114 | 13.4 MB | Steam 商店宣传图、截图、胶囊图与尺寸表；非源码、非作者脚本、非编译/运行资源 | C |
| C3 `clean/steamworks-valve` | `sdk/` | 511 | 235.3 MB | Steamworks SDK（`public/`、`redistributable_bin/`、`tools/ContentBuilder/steamcmd`、示例等），Valve 版权外部套件；仅 `make.bat`/`steambuild*.bat` 打包阶段引用 | C |
| C3 `clean/steamworks-valve` | `steam/` | 53 | 8.92 MB | Valve Steamworks 头文件与 `lib/`，被 `steam.h` `#include "steam/steam_api.h"`，但属于 Valve 版权、可联网获取的专有外部依赖 | C |
| C3 `clean/steamworks-valve` | `steam_api.dll`、`steam_api.lib`、`steam_api64.dll`、`steam_api64.lib`、`minizip/release32/steam_api.dll` | 5 | 1.40 MB | Valve Steamworks 导入库/运行时 DLL；虽被 `make.bat`/`.vcxproj` 链接或复制，按任务要求不随仓库分发 | C |
| C4 `clean/thirdparty-tools` | `Pngyu/` | 9 | 14.5 MB | 第三方 PNG 压缩工具（Qt DLL、pngquant 等），非作者原创、非编译必需 | C |
| C4 `clean/thirdparty-tools` | `minizip/include/`、`minizip/lib/` | 36 | 2.22 MB | minizip-ng / zlib-ng / zstd / lzma / bzip2 第三方头文件与预编译库；当前根工程不使用，`minizip/make.bat` 为旧实验脚本 | C |
| C5 `clean/build-intermediates` | `.vs/` | 38 | 1410.3 MB | Visual Studio 本地缓存（`.vsidx`、`.suo`、`Browse.VC.db`、ipch 等），可由 IDE 重建 | C |
| C5 `clean/build-intermediates` | `Temp/` | 52 | 19.2 MB | VS 中间产物（`.obj`、`.tlog`、`.iobj`、`.pdb`、`.recipe`），属于编译中间产物 | C |
| C5 `clean/build-intermediates` | `icon_.rc`、`icon32.res`、`icon64.res` | 3 | 0.06 MB | `make.bat` 第 7–10 行自动生成：由 `icon.rc` 复制替换日期得到 `icon_.rc`，再用 `windres` 生成 32/64 位 `.res`；`git show bb59da4` 证实随 `make.bat` 日期改动一起变化 | C |
| C5 `clean/build-intermediates` | `block.res` | 1 | 0.063 MB | `g++ -save-temps -flto` 生成的 LTO 符号解析中间文件（文本为 `block.o` 等符号表），不是资源文件；随编译变化 | C |
| C5 `clean/build-intermediates` | `icon.aps`、`icon_vs.aps` | 2 | 0.11 MB | Visual Studio 资源编辑器缓存文件，非编译必需、非作者脚本 | C |
| C6 `clean/test-output` | `test/` | 116 | 0.92 MB | `make.bat` 第 40–45 行自动重建的运行测试拷贝（exe/data/dll），属于自动生成的测试输出，非作者测试源码 | C |

## 2. 半清理（全部完整清理完成后再执行）

| 计划轮次/分支 | 路径 | 文件数 | 约大小 | 依据与用途 | 决定 |
| --- | --- | ---: | ---: | --- | --- |
| H1 `clean/half/video` | `video/0/ffmpeg_make.bat`、`video/1/裁剪.bat`、`video/rush/裁剪.bat` | 3 | <0.01 MB | 原作者编写的视频裁剪/合成 ffmpeg 脚本，但仅用于处理已清理的演示视频；按规则移入 `.trash/video/...`，删除空的原 `video/` 目录 | H |
| H2 `clean/half/bugtest` | `bugtest/`、`bugtest2/`、`bugtest3/`、`bugtest4/`、`bugtest5/`、`bugtest6/` | 15 | ~7.9 MB | 原作者自创的 BUG 测试压缩包与日志（`bugtest*.zip`、`test*_log.txt`），属于不清理内容里的“BUG 等的测试”；按规则保持原结构移入 `.trash/bugtest*/...`，删除原目录 | H |

> 半清理轮次需同步维护 `/.trash/README.md`：风格类似根目录 `README.md`，解释半清理是什么、为什么保留这些文件，并列出 `.trash/` 中文件的原路径、用途与来源轮次。
>
> 上游同步脚本考虑项：命中 `.gitignore` 中 `# 半清理` 路径的变更，可映射到 `.trash/<原路径>`（保持原相对路径），不直接丢弃也不放回原路径。

## 3. 保留（K）

| 路径 | 文件数 | 约大小 | 用途/依据 |
| --- | ---: | ---: | --- |
| `main.cpp`、`window.cpp/h`、`board.cpp/h`、`block.cpp/h`、`disp.cpp/h`、`disp_.h`、`sound.cpp/h`、`lan.cpp/h`、`reg.cpp/h`、`cab.cpp/h`、`steam.cpp/h`、`version.h` | 19 | ~0.25 MB | 游戏核心源码（纯手工编写原版代码，不得修改） |
| `MineSweeperRush.sln`、`MineSweeperRush.vcxproj`、`MineSweeperRush.vcxproj.filters`、`MineSweeperRush.vcxproj.user` | 4 | ~0.02 MB | Visual Studio 工程/解决方案与调试工作目录配置 |
| `make.bat`、`format.bat`、`steam.bat`、`steambuild.bat`、`steambuild_test.bat` | 5 | ~0.01 MB | 原作者自创构建/格式化/Steam 启动与打包脚本，必须保留 |
| `icon.rc`、`icon_vs.rc`、`MineSweeperRush.ico`、`MineSweeperRush_old.ico`、`icon/` | 17 | ~0.16 MB | 图标与版本资源源文件（`icon.rc`/`icon_vs.rc` 直接用于资源编译；`icon_.rc` 与 `.res` 为生成物见 C5） |
| `mingw32`、`mingw64` | 2 | <0.01 MB | Git symlink（mode 120000），指向作者机器的 MinGW 工具链目录；保留指针文件，README 说明需自备工具链 |
| `data/`、`data.cab`、`gencab/` | 113 | ~0.53 MB | 运行时资源源目录（`lan/`、`mid/`、`png/`、`wav/`）、打包后的运行时资源 `data.cab`，以及原作者生成 CAB 的 PowerShell 脚本 |
| `release32/`、`release64/`、`Output/` | 14 | ~2.4 MB | 上游构建产物（`release*` 强制保留；`Output/` 为 VS 输出目录且被 `.vcxproj.user` 引用，保守保留） |
| `LICENSE`、`.gitattributes` | 2 | ~0.03 MB | GPL-3.0 许可与 Git 属性 |
| `readme.txt`、`help.txt`、`guide.txt`、`guide_.txt`、`about.txt`、`description.txt`、`achievement.txt`、`MineSweeperRush 更新.txt`、`note.txt`、`bugrepair.txt`、`steamapi.txt`、`去版权清单.txt` | 12 | ~0.03 MB | 作者游戏/成就说明、更新日志、开发备忘与心路历程（含 `note.txt`、`bugrepair.txt`，按规则不移动不删除） |
| `自动扫雷程序研究进展.pdf`、`time.xlsx`、`minecraft.png` | 3 | ~1.0 MB | 研究资料/表格/杂项素材，归属或用途不确定，按“难以确定保留”处理 |
| `display.pp` | 1 | ~0.10 MB | 原作者 Pascal Display 单元源码（文件头：Copyright 2014，更新时间 2017-12-07；类似 Free Pascal `Graph` 单元，使用 GDI+ 绘图/窗口/音频/输入事件），属作者自创源码，保留 |
| `disp.dll` | 1 | ~0.11 MB | 由 `display.pp` 编译的旧 Pascal Display 运行时 DLL；当前工程不引用，但旧备份脚本 `back_pascal_c/make.bat` 仍复制它，作为作者历史构建产物保守保留 |
| `back_pascal_c/` | 14 | ~0.55 MB | 原作者早期源码备份（含旧 `make.bat`、`MineSweeperTetris.exe`），属于作者代码/历史，保留 |
| `language/` | 377 | ~1.95 MB | 原作者本地化/Steam 商店页面生成脚本（`*.ps1`）与生成结果，含作者自创脚本，保守保留 |
| `minizip/lan.cpp`、`minizip/lan.zip`、`minizip/make.bat`、`minizip/release32/` | 115 | ~2.2 MB | 作者旧脚本/旧源码及旧 `release32` 构建（其中 Valve DLL 已单列 C3）；因含作者代码且路径属于 `release32`，保留 |
| `AI/` | — | — | 本次清理的分类清单、TODO、同步脚本与记录（AI 内容统一放此目录） |
| `README.md`、`.gitignore` | 2 | — | 仓库说明与忽略规则（`AGENTS.md` 仅保留在外层工作区） |

### 后续可选（清理完成后）

- 已创建第三仓库 `yzc3582/MineSweeperTetris-Analysis-Extra-Assets`（<https://github.com/yzc3582/MineSweeperTetris-Analysis-Extra-Assets>），从清理前提交 `bb59da4a8450542745733694f903f09d1560711a` 恢复 `video/` 的 11 个媒体文件与 `storeimage/` 的 114 个商店图片（3 个视频 `.bat` 脚本仍保留在 `.trash/video/`）。

## 4. 关键依赖证据

- `MineSweeperRush.vcxproj`：`ClCompile` 为根目录 10 个 `.cpp`；`ResourceCompile` 为 `icon_vs.rc`；输出目录 `Output\$(Platform)\$(Configuration)\`，中间目录 `Temp\$(Platform)\$(Configuration)\`；链接 `steam_api.lib`（Win32）或 `steam_api64.lib`（x64）以及 `msimg32/winmm/gdiplus/setupapi`；PostBuildEvent 复制 `steam_api*.dll`、`steam_appid.txt`、`data.cab`。
- 源码：`disp.cpp` 包含 `version.h`（由 `make.bat` 写入版本日期，但 VS 工程不会自动生成，故保留）；`steam.h` 包含 `steam/steam_api.h`；`lan.cpp` 读取 `./data/lan/`；`sound.cpp` 读取 `./data/wav/`、`./data/mid/`；`window.cpp` 读取 `./data/png/`、`./data/MineSweeperRush.ico`；`cab.cpp` 读取 `./data.cab`。
- 生成物证据（`git show bb59da4` / `git log --stat`）：仅修改 `make.bat` 一行（`wmic` 改为 PowerShell 取日期），`icon_.rc`、`icon32.res`、`icon64.res`、`block.res`、`version.h`、`release*/` 与 `test/` 中的 exe 随之变化。`icon_.rc` 由 `make.bat` 第 7–8 行从 `icon.rc` 生成；`icon32.res`/`icon64.res` 由 `windres` 从 `icon_.rc` 生成；`block.res` 是 `g++ -save-temps -flto` 生成的 LTO 中间文件（内容为符号表文本），非资源文件；`*.aps` 为 VS 资源编辑器缓存。
- Valve 版权文件：`steam/`、`sdk/`、`steam_api*.lib`、`steam_api*.dll` 均为 Steamworks/Valve 发布的外部文件；按任务要求清理，README 中说明编译前需自行从 Steamworks SDK 获取补齐。
