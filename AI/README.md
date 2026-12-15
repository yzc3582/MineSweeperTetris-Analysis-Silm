# AI 工作目录说明

本目录集中保存本次源码清理任务的 AI 记录、同步脚本与测试记录。除仓库根目录的 `README.md` 外，所有新增的 AI 内容都放在 `AI/` 内；`AGENTS.md` 仅保留在外层工作区，不放入内层仓库。

## 相关仓库

- 额外素材仓库 Extra-Assets：<https://github.com/yzc3582/MineSweeperTetris-Analysis-Extra-Assets>。阶段 D 从清理前提交 `bb59da4a8450542745733694f903f09d1560711a` 恢复了 `video/` 的 11 个媒体文件和 `storeimage/` 的 114 个商店图片；视频处理 `.bat` 脚本不在该仓库，仍保存在主仓库 `.trash/video/`。

## 目录内容

| 文件 | 用途 |
| --- | --- |
| `AI/README.md` | 本说明：目录总览、同步脚本用法、同步状态、测试记录与自动化建议 |
| `AI/classification.md` | 清理分类清单：路径、大小、是否编译必需、用途、处理决定与计划轮次 |
| `AI/TODO.md` | 清理阶段进度、交付验收清单与按时间追加的状态日志 |
| `AI/sync_upstream.py` | 以上游 commit 为单位同步 `axpokl/MineSweeperTetris` 更新的 Python 脚本 |
| `AI/sync_state.json` | 同步状态：最后同步的上游 commit SHA 及已处理的提交/丢弃/半清理记录 |
| `AI/.gitignore` | 忽略运行/测试脚本产生的 Python 缓存（`__pycache__/`、`*.py[cod]`） |

## 同步脚本 `AI/sync_upstream.py`

### 行为概要

- 仅依赖 Python 3 标准库，通过 `subprocess` 调用系统全局 `git`/`ssh`；**不读取、不设置、不依赖任何临时 SSH key，也不设置 `GIT_SSH_COMMAND`**，完全沿用调用者/系统的全局 SSH 配置。
- 默认上游为 SSH 地址 `git@github.com:axpokl/MineSweeperTetris.git`，默认目标分支为 `main`；脚本拒绝 `http://`/`https://` 等非 SSH 远端地址（本地路径仅用于离线测试）。
- **只依据上游 commit 内容同步**：通过 `git diff-tree --raw -z` 读取每个上游 commit 相对第一父提交的新增/修改/删除/重命名/二进制变更，不使用本地工作区扫描结果推断差异。第一父链逻辑避免 merge 提交重复应用（merge 提交按第一父 diff 应用其合并结果）。
- 按上游 commit 顺序逐个应用到当前目标分支，每个提交保留原提交说明并附加对应关系：
  ```text
  Upstream-Commit: <上游 commit SHA>
  Upstream-Repo: <上游仓库地址>
  ```
  同时更新并提交 `AI/sync_state.json`；重复运行幂等，无需新提交时直接报告“已是最新”。
- 读取目标仓库根目录 `.gitignore` 的两段规则并联合脚本内置兜底规则生效：
  - `# 全清理（文件夹内已无残留）`（`storeimage/`、`sdk/`、`steam/`、Valve `steam_api*`、第三方工具、构建中间产物、`test/` 等）：同步时跳过并打印/记录被丢弃路径，绝不重新带入提交；
  - `# 半清理`（`video/`、`bugtest*/`）：默认把上游变更映射到 `.trash/<原路径>`（保持原相对路径），不恢复到原路径；
  - 普通忽略规则（如 `*.o`）同样跳过并记录。
- **`.gitignore` 一致性警告**：脚本启动时会比较内置兜底规则与 `.gitignore` 两段规则；若内置规则缺失、或 `.gitignore` 出现内置规则之外的条目，会输出“警告：…”到 stderr（两者仍会联合生效），便于发现规则漂移。
- **半清理保护与 `.trash/README.md` 维护**：
  - 默认不允许覆盖或删除 `.trash/` 中已存在且内容不同的文件；遇到冲突会中止并提示使用 `--allow-trash-overwrite` 显式确认，不会静默覆盖原作者文件；
  - 每次同步半清理路径时会在 `.trash/README.md` 末尾维护“上游同步记录”小节并输出提示。
- **安全中止与回滚**：目标工作区不干净、当前分支不匹配、上游历史被改写、普通文件内容与上游旧版本不一致、半清理目标冲突等情况都会报错中止；应用阶段出错会 `git reset --hard` 回滚到同步前 HEAD 并清理本次新增的未跟踪文件。推送使用普通 fast-forward 推送，绝不强推；推送失败时保留本地提交并提示手动处理。

### 常用命令

在目标仓库根目录（例如 `MineSweeperTetris-Analysis`）执行：

```bat
:: 预览将同步的提交与文件（不修改文件、不提交、不推送）
python AI/sync_upstream.py --dry-run

:: 仅本地生成同步提交（默认读取 AI/sync_state.json）
python AI/sync_upstream.py

:: 应用完成后通过 SSH 普通推送目标分支（非强推）
python AI/sync_upstream.py --push

:: 指定上游/目标分支、起点或只同步到某个上游提交
python AI/sync_upstream.py --upstream git@github.com:axpokl/MineSweeperTetris.git ^
  --upstream-branch main --target-branch main ^
  --last-synced <上游起始SHA> --until-commit <上游结束SHA>

:: 关闭半清理映射（命中半清理规则时直接丢弃并记录）
python AI/sync_upstream.py --no-half-clean-map --dry-run

:: 显式允许覆盖/删除 .trash 中已存在的同名文件（确认后再使用）
python AI/sync_upstream.py --allow-trash-overwrite
```

主要参数：`--upstream/--upstream-repo`、`--upstream-branch`、`--target-dir`、`--target-branch`、`--target-remote/--target-repo`（默认取 `origin`）、`--last-synced/--start-commit`（exclusive）、`--until-commit`（inclusive）、`--state-file`（默认 `AI/sync_state.json`）、`--map-half-clean`/`--no-half-clean-map`、`--allow-trash-overwrite`、`--dry-run`、`--push`。

### 当前同步状态

- `AI/sync_state.json` 记录的 `last_synced_upstream` 为 `bb59da4a8450542745733694f903f09d1560711a`（上游 `main` 的 `wmic fix`，即当前上游 HEAD）；当前没有待同步的上游新提交。
- 若上游新增提交，可先运行 `--dry-run` 检查将被保留、丢弃及映射到 `.trash/` 的文件，再执行同步。
- 脚本不会修改原版源码逻辑；仅因排除规则丢弃文件时会在输出与状态文件历史中列出路径。
## 测试记录

测试日期：2026-12-15；环境：Windows、Python 3.14.11、系统全局 `git`。

1. **语法/帮助检查**：`python -m py_compile AI/sync_upstream.py` 与 `python AI/sync_upstream.py --help` 通过。
2. **受控同步测试**：在系统临时目录创建合成上游仓库（4 个提交）与清理后的合成目标仓库（含 `.gitignore`、`.trash/`、`AI/sync_state.json`），全部用例通过（输出 `ALL TESTS PASSED`）：
   - `--dry-run`：预览 4 个提交，标出全清理丢弃（`storeimage/new.png` 等）与半清理映射（`bugtest7/new.txt -> .trash/bugtest7/new.txt`），不修改目标仓库；
   - 逐 commit 同步 U1–U2：普通文件修改、二进制修改、重命名（`src/main.cpp -> src/core.cpp`、带空格文件名重命名）、全清理路径丢弃、半清理新路径写入 `.trash/`、`.trash/README.md` 自动追加记录、`AI/sync_state.json` 更新、提交保留原说明及 `Upstream-Commit` 对应关系；
   - 幂等性：再以已同步到 U2 的上游分支运行，输出“已是最新”，不产生提交；
   - 半清理覆盖冲突（未加 `--allow-trash-overwrite`）：安全中止、回滚到原 HEAD、工作区干净、状态文件未推进；
   - 加 `--allow-trash-overwrite` 同步 U3：允许更新 `.trash/bugtest2/log.txt`，同时应用普通新增/删除并丢弃 `sdk/foo.h`；
   - 普通文件冲突（U4）：检测到本地内容与上游旧版本不一致，安全中止并回滚；
   - `.gitignore` 与内置规则不一致：stderr 输出“内置【全清理】规则未出现在 .gitignore …：/sdk/”警告；
   - HTTPS 上游地址被拒绝（退出码 2），未进行网络操作；
   - `--no-half-clean-map --dry-run`：半清理路径显示为 `丢弃[half-disabled]`。
3. **真实上游 `--dry-run`**：在主仓库以默认 SSH 上游运行，确认当前上游 HEAD 与 `AI/sync_state.json` 一致，返回“已是最新”，未修改文件，也未执行真实推送。

## 后续自动化建议（GitHub Actions）

可在外层工作区仓库或主仓库添加定时/手动触发的 workflow，通过 Secrets 提供**有写入权限的部署密钥**（Settings → Deploy keys）或改用 GitHub App 签发令牌；**不要把任何私钥提交进仓库**。工作流让脚本先在本地 `main` 上生成与上游一一对应的提交，再推送到临时分支并创建 PR 供人工检查（构建验证、丢弃/半清理映射确认）后合并：

```yaml
name: Sync upstream
on:
  workflow_dispatch:
  schedule:
    - cron: '0 3 * * 1'
permissions:
  contents: write
  pull-requests: write
jobs:
  sync:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          ref: main
          fetch-depth: 0
          ssh-key: ${{ secrets.SYNC_DEPLOY_KEY }}
      - uses: actions/setup-python@v5
        with:
          python-version: '3.x'
      - name: Dry run
        run: python AI/sync_upstream.py --dry-run
      - name: Sync on local main
        id: sync
        run: |
          before=$(git rev-parse HEAD)
          python AI/sync_upstream.py
          if [ "$before" = "$(git rev-parse HEAD)" ]; then
            echo "changed=false" >> "$GITHUB_OUTPUT"
          else
            echo "changed=true" >> "$GITHUB_OUTPUT"
          fi
      - name: Push branch and open PR
        if: steps.sync.outputs.changed == 'true'
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: |
          branch="sync/upstream-${GITHUB_RUN_ID}"
          git push origin "HEAD:refs/heads/${branch}"
          gh pr create --base main --head "${branch}" \
            --title "chore: sync upstream commits" \
            --body "由 AI/sync_upstream.py 自动同步，请检查丢弃路径、.trash/ 半清理映射与编译结果后再合并。"
```

说明：`actions/checkout` 的 `ssh-key` 输入会用部署密钥配置本次作业的 SSH 认证；脚本本身只调用系统全局 `git`/`ssh`，因此不需要也不应在仓库中保存任何临时私钥。若组织策略不允许 Deploy Key，可改用 GitHub App 安装令牌并通过 `git` 的 credential helper 或 SSH 配置完成认证。

