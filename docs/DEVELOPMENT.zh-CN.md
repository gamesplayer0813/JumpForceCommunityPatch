# 开发环境

[English](DEVELOPMENT.md) · [简体中文](DEVELOPMENT.zh-CN.md) · [繁體中文](DEVELOPMENT.zh-TW.md) · [日本語](DEVELOPMENT.ja.md)

[首页](../README.zh-CN.md) · [测试计划](ROADMAP.zh-CN.md) · [语言设置](LANGUAGES.zh-CN.md)

> **Steam 3.02 · 构建 `8523149`**。本机已有其他启动器，经 Steam 启动后已验证临时离线包能在游戏内生效。尚未验证纯原版启动器。请保留控制台直到清理完毕，不要手动复制生成的 PAK。

## Windows 11 x64

仅支持 Windows 11 x64 客户端和已拥有、已安装的 Steam 版 JUMP FORCE。项目不提供游戏文件、DLC 或 DLC 角色解锁器。使用 DLC 需要对应的 Steam 权限。

使用 Git 和 x64 CPython 3.11 至 3.14。`requirements-menu.txt` 包含菜单编译依赖，`requirements-intro.txt` 用于可选的短片头。UAssetGUI 需要 [.NET 8 桌面运行时 x64](https://dotnet.microsoft.com/en-us/download/dotnet/8.0)。反馈页和测试记录可直接用浏览器打开。

```powershell
git clone https://github.com/gamesplayer0813/JumpForceCommunityPatch.git
Set-Location JumpForceCommunityPatch
python -m pip install -r requirements-menu.txt
python -m pip install -r requirements-intro.txt
python -m jfcp setup
python -m jfcp doctor
python -m jfcp probe
python -m jfcp snapshot
```

自动定位失败时，用 `python -m jfcp setup --game "D:\SteamLibrary\steamapps\common\JUMP FORCE"` 指定实际目录，该目录应包含 `JUMP_FORCE` 和 `Engine`。仓库放在游戏目录外。路径只写入 `.local/config.json`，再次显式指定即可更换。

安装脚本把 [repak 0.2.3](https://github.com/trumank/repak/releases/tag/v0.2.3) 和 [UAssetGUI 1.1.0](https://github.com/atenfyr/UAssetGUI/releases/tag/v1.1.0) 放入 `.local/tools/`，使用 [toolchain.py](../jfcp/toolchain.py) 固定的 SHA-256 验证下载和可执行文件。再次运行会复用通过验证的工具。无需全局安装或修改 PATH。升级时先审查上游版本和哈希，再更新并重跑测试。

## 语言和平台

`--lang zh-CN`、`--lang zh-TW`、`--lang en`、`--lang ja` 分别选择工具的简体中文、繁体中文、英文、日文。[游戏文字](LANGUAGES.zh-CN.md)单独设置。操作前检查 Windows 11 x64 客户端，拒绝 Windows 10、Windows Server 和其他平台。持续集成环境只验证独立组件和平台限制。文档和离线记录表可独立查阅。

## 命令

命令前加 `python -m jfcp`。先阅读[启动器指南](MENU.zh-CN.md)，`offline play --start offline --guard` 仅供离线测试。

| 命令 | 功能 |
| --- | --- |
| `setup [--game PATH]` | 检查 Steam 目录，安装工具、模拟打包并保存路径。 |
| `doctor` | 检查工具哈希、构建号、6 个 V4 包尾和非空签名文件，并报告额外资源包和已知的备用启动器。不会验证数字签名。 |
| `tools` | 安装或修复便携工具，无需游戏数据。 |
| `smoke` | 使用模拟数据打包并回读 V4 资源包。 |
| `survey [--exports]` | 筛查游戏 Content 或 `.local/exports/` 的独立文件，清单写入 `.local/reports/`。 |
| `probe [--all]` | 在副本上导出、重建一个或全部独立媒体资源，核对 SHA-256。 |
| `snapshot [name]` | 将游戏目录内所有文件的相对路径和 SHA-256 存到 `.local/snapshots/`，默认名为 `initial`，不覆盖旧快照。 |
| `verify [name]` | 重新计算哈希，出现新增、缺失、改动或版本变化时返回非零状态。 |
| `pack NAME` | 验证并打包 `.local/stage/NAME` 下的自有内容。 |
| `text audit` / `text status` | 检查已安装的菜单和字幕资源，或读取语言偏好。 |
| `text preview LANG` / `text set LANG` / `text restore` | 预览、应用或还原当前用户的游戏文字语言。应用或还原前退出游戏。 |
| `gbc inspect` | 检查固定版本的共享战斗数据和两条破防路径。 |
| `gbc actors` / `gbc charge` | 检查角色独立流程和相邻判定窗口。 |
| `menu play` / `menu backup` | 打开本机启动器或备份最近的存档。 |
| `offline build` / `offline play` | 生成核验过的离线候选，或开启临时会话。两项战斗实验默认关闭。 |
| `offline pair --start gbc-lab` / `offline pair --start asta-lab` | 核对成对的本地包，生成空白[练习记录表](MENU.zh-CN.md#practice)，不安装。实测时用 `offline play` 搭配同一入口，只有 B 组分别加 `--guard` 或 `--tracking`。 |
| `battle check` / `battle report` | 执行六组资源模拟，或重新生成本机报告。 |
| `battle run` / `battle suite` | 尝试单场或整套离线自动对战。请先看[锁屏和大厅条件](BATTLE.zh-CN.md)。 |
| `offline status` / `offline restore` | 检查会话或在游戏退出后恢复中断的会话。 |
| `gbc build` / `gbc build --load-check` | 旧版研究包。单独使用防御图会误拦自由状态下的满蓄力。 |
| `gbc remove` / `menu remove` | 仅移除有记录且验证一致的旧包。 |

创建或对照快照前退出游戏并等 Steam 更新完毕。快照包含现有模组，不能替代备份。主动升级后可用 `snapshot after-update` 创建新基准。

## 验证范围

本机参考版本的 Steam 应用 ID 为 `816020`，构建号 `8523149`，程序含 UE 4.19 标记。6 个 V4 包的总索引均已加密。包尾信息不能证明补丁已加载。项目不分发游戏文件、密钥、修改版程序或第三方工具。

已验证 Movies 下 191 个独立的 `.uasset` 文件。UAssetGUI 1.1.0 将零长度文本表导成 `null`，直接重建会产生差异。仅当直接回读不一致且 `GatherableTextData` 为 `null` 时，检查器才尝试将它改为空数组 `[]`。191 份副本随后都与原哈希一致。可查阅 [UAssetAPI 读写实现](https://github.com/atenfyr/UAssetAPI/blob/v1.1.0/UAssetAPI/UAsset.cs)和[本地检查逻辑](../jfcp/toolchain.py)。

[GBC 候选](GBC.zh-CN.md)核对防御流程、满蓄力释放分支和成对攻击记录，无需媒体编辑器。实测结束后，3,474 个文件与本机快照完全一致。

## 区分视频和战斗数据

`survey` 找到 187 个 MP4 引用、3 个媒体播放器标记和 1 个媒体纹理标记。`Movies/SkillAsset` 的 170 个文件都引用了 MP4。没有独立的 `.uexp` 文件。此命令不会打开 PAK。

将有权使用的独立资源副本按原有目录结构放在 `.local/exports/`，运行 `python -m jfcp survey --exports`。`.local/reports/exports.json` 只记录相对路径、是否存在配套的 `.uasset` 和类型提示，不包含文件内容。

[Olganix 的 jumpforceTool](https://github.com/Olganix/jumpforceTool) 介绍了带 `BNDFLL` 标记的部分 `.uexp` 文件。筛查器会标记相关文件及 `.prm`、`.prmdef`、`.frmd`、`.asb`、`.apb` 等线索。标记可能偶然出现或缺失，需通过实际行为对照确认用途。

## 打包实验

实验名称可用小写字母、数字、短横线和下划线。把自有的已烘焙资源放入独立目录，例如

```text
.local/stage/gbc-01/JUMP_FORCE/Content/Example/
    Test.uasset
    Test.uexp
```

运行 `python -m jfcp pack gbc-01`。允许独立的 `.uasset`，但 `.uexp`、`.ubulk` 必须有同名主文件。请带齐配套资源。工具无法推断所有依赖关系或验证资源内部功能，会拒绝无关文件、空文件和链接。

通用 `pack` 在 `.local/builds/` 下生成挂载点为 `../../../` 的 V4 包和哈希清单。会话构建只使用审查过的规则和已验证的本机来源，不接受外部包路径。

## 开发者检查

```powershell
python -m unittest discover -s tests -v
node --check playtest/app.js
node --check menu/app.js
node feedback/render.cjs --check
node --test tests/playtest.test.js tests/feedback.test.js tests/menu.test.js tests/timing.test.js
python -m unittest discover -s tests -p steam_check.py -v
```

先在测试环境运行 `python -m pip install -r requirements-menu.txt`。常规持续集成只用模拟数据。网页测试需要 Node.js 22 或以上版本。Windows 11 x64 可运行 `python -m jfcp tools` 配置打包器。最后一条为可选的本机集成测试，会读取已安装的 Steam 资源，核对角色目录和 Lua 路径，仅在临时目录构建、安装和移除实验包。不会启动 Steam 或游戏。

私有导出、录像、Steam 清单、配置备份和本地 PAK 必须留在 Git 外。发布前检查 `git diff --cached --stat`。分享经过检查的观察结果和时间点，提交合并请求时注明 AI 贡献。
