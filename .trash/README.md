# `.trash` 半清理保留区

本目录保存按清理规则进行“半清理”的原作者自创但较次要的文件（例如仅用于处理视频的脚本、BUG 测试包与日志）。这些文件不参与主程序编译，但仍属于原作者内容，因此不直接删除，而是保留在 `.trash/` 中。

## 半清理是什么

- **完整清理**直接删除与编译无关的外部套件、生成的中间产物、媒体素材等；
- **半清理**针对“属于不清理内容，但没那么重要”的文件：将文件从仓库原路径移动到 `.trash/`，保持原相对目录结构，并删除空的原目录；
- 原路径会登记到根目录 `.gitignore` 的 `# 半清理` 段，避免同步上游时重新出现；
- `.trash/` 本身不被 `.gitignore` 忽略，会随仓库提交，以便保留原作者内容并支持恢复；
- 上游同步脚本 `AI/sync_upstream.py` 命中半清理规则时会把变更映射到 `.trash/<原路径>`，并在本文件末尾追加“上游同步记录”；
- 根目录 `README.md` 描述当前仓库状态，本文件说明 `.trash/` 的保留内容及来源；
- 已清理的演示视频与 Steam 商店图片等美术素材恢复在额外素材仓库 <https://github.com/yzc3582/MineSweeperTetris-Analysis-Extra-Assets>（来自清理前提交 `bb59da4`），本目录中的 `video/*.bat` 脚本为其配套的原作者处理脚本。

## 当前保留文件

| `.trash/` 中路径 | 原路径 | 用途 | 来源轮次 |
| --- | --- | --- | --- |
| `.trash/video/0/ffmpeg_make.bat` | `video/0/ffmpeg_make.bat` | 原作者用于视频合成/裁剪的 ffmpeg 批处理脚本 | `clean/half/video` |
| `.trash/video/1/裁剪.bat` | `video/1/裁剪.bat` | 原作者视频裁剪批处理脚本 | `clean/half/video` |
| `.trash/video/rush/裁剪.bat` | `video/rush/裁剪.bat` | MineSweeper Rush 视频裁剪批处理脚本 | `clean/half/video` |
| `.trash/bugtest/bugtest.zip` | `bugtest/bugtest.zip` | 作者历史 BUG 测试压缩包 | `clean/half/bugtest` |
| `.trash/bugtest2/bugtest2.zip` | `bugtest2/bugtest2.zip` | 作者历史 BUG 测试压缩包 | `clean/half/bugtest` |
| `.trash/bugtest2/test11_log.txt` | `bugtest2/test11_log.txt` | BUG 测试日志 | `clean/half/bugtest` |
| `.trash/bugtest2/test12_log.txt` | `bugtest2/test12_log.txt` | BUG 测试日志 | `clean/half/bugtest` |
| `.trash/bugtest2/test13_log_1.txt` | `bugtest2/test13_log_1.txt` | BUG 测试日志（第 1 份） | `clean/half/bugtest` |
| `.trash/bugtest2/test13_log_2.txt` | `bugtest2/test13_log_2.txt` | BUG 测试日志（第 2 份） | `clean/half/bugtest` |
| `.trash/bugtest2/test13_log_3.txt` | `bugtest2/test13_log_3.txt` | BUG 测试日志（第 3 份） | `clean/half/bugtest` |
| `.trash/bugtest2/test13_log_4.txt` | `bugtest2/test13_log_4.txt` | BUG 测试日志（第 4 份） | `clean/half/bugtest` |
| `.trash/bugtest2/test13_log_5.txt` | `bugtest2/test13_log_5.txt` | BUG 测试日志（第 5 份） | `clean/half/bugtest` |
| `.trash/bugtest3/bugtest3.zip` | `bugtest3/bugtest3.zip` | 作者历史 BUG 测试压缩包 | `clean/half/bugtest` |
| `.trash/bugtest4/bugtest4.zip` | `bugtest4/bugtest4.zip` | 作者历史 BUG 测试压缩包 | `clean/half/bugtest` |
| `.trash/bugtest5/bugtest5.zip` | `bugtest5/bugtest5.zip` | 作者历史 BUG 测试压缩包 | `clean/half/bugtest` |
| `.trash/bugtest6/bugtest6_music_only.zip` | `bugtest6/bugtest6_music_only.zip` | 作者历史 BUG 测试压缩包（仅音乐相关测试） | `clean/half/bugtest` |
| `.trash/bugtest6/bugtest6_sound_only.zip` | `bugtest6/bugtest6_sound_only.zip` | 作者历史 BUG 测试压缩包（仅音效相关测试） | `clean/half/bugtest` |
| `.trash/bugtest6/bugtest6_soundtest.zip` | `bugtest6/bugtest6_soundtest.zip` | 作者历史 BUG 测试压缩包（声音测试） | `clean/half/bugtest` |