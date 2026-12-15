# 清理工作 TODO

> 动态更新本文件以记录各阶段完成度。

## 阶段 A：准备
- [x] 克隆并检查内层仓库（主仓库已由用户克隆，334 commits，origin/upstream 均为 SSH）
- [x] 创建初始 `README.md`（必须在首次删除前）
- [x] 创建内层根目录 `.gitignore`（内层不放 `AGENTS.md`，其仅保留在外层）
- [x] 创建 `AI/` 分类清单（`AI/classification.md`）
- [x] 提交并推送到主分支 `main`

## 阶段 B1：完整清理（全部分支使用 `clean/<类别>`）
- [x] C1 `clean/video`：清理演示视频文件（保留 3 个 `.bat` 脚本待半清理）
- [x] C2 `clean/storeimage`：清理仓库商店宣传图片等媒体资产（114 files）
- [x] C3 `clean/steamworks-valve`：清理 `sdk/`、`steam/`、`steam_api*.{lib,dll}` 及嵌套 Valve DLL（569 files）
- [x] C4 `clean/thirdparty-tools`：清理 `Pngyu/`、`minizip/include/`、`minizip/lib/`（45 files）
- [x] C5 `clean/build-intermediates`：清理 `.vs/`、`Temp/`、`icon_.rc`、`icon32.res`、`icon64.res`、`block.res`、`icon.aps`、`icon_vs.aps`（96 files）
- [x] C6 `clean/test-output`：清理 `test/`（116 files）

## 阶段 B2：半清理（全部完整清理完成后）
- [x] H1 `clean/half/video`：将 3 个视频处理脚本移入 `.trash/video/...`，删除空的 `video/` 目录
- [x] H2 `clean/half/bugtest`：将 `bugtest/`、`bugtest2/`…`bugtest6/` 按原结构移入 `.trash/`，删除原目录
- [x] 创建并维护 `/.trash/README.md`（类似根目录 README，解释半清理含义并列出保留文件的原路径/用途）
- [x] 校验所有原作者脚本（`make.bat`、`format.bat`、`steam*.bat` 等）仍存在

## 阶段 C：副仓库、同步脚本与说明
- [x] 生成并推送 `MineSweeperTetris-Analysis-Silm`（无上游历史，树与主仓库一致）
- [x] 编写并测试 `AI/sync_upstream.py`（`--dry-run` + 受控同步验证；考虑将命中半清理规则的变更映射到 `.trash/`）
- [x] 测试记录与自动化建议写入 `AI/README.md`
- [x] 最终核验并更新本 TODO

## 阶段 D：清理完成后的可选后续
- [x] 创建第三仓库 `yzc3582/MineSweeperTetris-Analysis-Extra-Assets`（<https://github.com/yzc3582/MineSweeperTetris-Analysis-Extra-Assets>），从清理前提交 `bb59da4a8450542745733694f903f09d1560711a` 恢复 `video/` 11 个媒体文件与 `storeimage/` 114 个商店图片（不含 `.bat` 脚本）

## 状态日志
- 2026-12-14：完成分类调查，创建 `AI/classification.md` 与本 TODO。
- 2026-12-15：完成 C1 `clean/video`（11 个视频文件），分支已推送并合并。
- 2026-12-15：完成 C2 `clean/storeimage`（114 个商店/宣传图片文件），分支已推送并合并。
- 2026-12-15：完成 C3 `clean/steamworks-valve`（569 个 Valve/Steamworks 外部文件），分支已推送并合并。
- 2026-12-15：完成 C4 `clean/thirdparty-tools`（45 个第三方工具/库文件），分支已推送并合并。
- 2026-12-15：完成 C5 `clean/build-intermediates`（96 个构建中间产物/缓存文件），分支已推送并合并。
- 2026-12-15：完成 C6 `clean/test-output`（116 个自动生成的运行测试拷贝文件），分支已推送并合并。
- 2026-12-15：完成 H1 `clean/half/video`（3 个视频处理脚本移入 `.trash/video/`，创建 `/.trash/README.md`），分支已推送并合并。
- 2026-12-15：完成 H2 `clean/half/bugtest`（6 个目录、15 个 BUG 测试文件移入 `.trash/bugtest*/`，更新 `/.trash/README.md`），分支已推送并合并。
- 2026-12-15：复核 `display.pp` / `disp.dll`：确认 `display.pp` 为原作者 2014~2017 年的 Pascal Display 运行时单元源码（文件头标注 Copyright 2014、更新 2017-12-07），`disp.dll` 为其旧编译产物；按保守原则保留并更新 README/分类说明。
- 2026-12-15：创建并推送副仓库 `MineSweeperTetris-Analysis-Silm` 的无父初始提交（仅 1 个干净初始提交，不含上游历史）。
- 2026-12-15：编写 `AI/sync_upstream.py`、`AI/sync_state.json`、`AI/README.md`、`AI/.gitignore`；受控合成上游/目标测试通过（dry-run、逐 commit 同步、普通/二进制/重命名、全清理丢弃、半清理映射 `.trash/`、冲突回滚、`--allow-trash-overwrite`、幂等、`.gitignore` 不一致警告、HTTPS 拒绝）。
- 2026-12-15：真实上游 `--dry-run` 验证通过（输出“已是最新”，上游 HEAD `bb59da4a84`）；副仓库 Silm 已同步最终 AI 文件与文档并推送，最终树与主仓库一致，仅含少量本仓库提交、无上游历史；完成最终验收核验。
- 2026-12-15：阶段 D 完成：创建并推送第三仓库 `yzc3582/MineSweeperTetris-Analysis-Extra-Assets`，从清理前提交 `bb59da4a8450542745733694f903f09d1560711a` 恢复 `video/` 11 个演示/宣传媒体文件与 `storeimage/` 114 个 Steam 商店图片（共 125 个素材文件，约 300.2 MiB），未包含 `.bat` 脚本（仍保留在主仓库 `.trash/video/`）；主仓库/外层 README 与 AI 记录已补充该仓库链接，并已同步到 Silm。
