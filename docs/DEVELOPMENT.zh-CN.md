# 开发环境

[English](DEVELOPMENT.md) · [简体中文](DEVELOPMENT.zh-CN.md) · [繁體中文](DEVELOPMENT.zh-TW.md) · [日本語](DEVELOPMENT.ja.md)

[首页](../README.zh-CN.md) · [测试计划](ROADMAP.zh-CN.md) · [语言设置](LANGUAGES.zh-CN.md)

> **Steam 3.02 实测结果**。未签名的菜单 PAK 导致客户端在运行 Lua 前退出。散装文件测试仍显示原版选人页和 3D 大厅。工具已阻止安装未签名包，包括 GBC 和站姿检查。请勿手工复制生成的 PAK 到游戏目录。旧版用户请退出游戏后按实际安装项目运行 `python -m jfcp menu remove` 或 `python -m jfcp gbc remove`。

## Windows 11 x64

仅支持 Windows 11 x64 客户端和已拥有、已安装的 Steam 版 JUMP FORCE。项目不提供游戏文件、DLC 或 DLC 角色解锁器。使用 DLC 需要对应的 Steam 权限。

准备 Git 和 Python 3.11 或以上版本。工具只依赖 Python 标准库。UAssetGUI 另需 [.NET 8 桌面运行时 x64](https://dotnet.microsoft.com/en-us/download/dotnet/8.0)。离线记录表不需要 Python 或 Node.js。

```powershell
git clone https://github.com/gamesplayer0813/JumpForceCommunityPatch.git
Set-Location JumpForceCommunityPatch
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

只读检查、本机研究构建和移除有记录的旧包。Steam 签名版本已禁用安装。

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
| `gbc build` | 核对源包哈希并生成本机实验包。 |
| `gbc build --load-check` | 单独生成待机姿势检查包。 |
| `gbc remove` / `menu remove` | 只读检查、本机研究构建和移除有记录的旧包。Steam 签名版本已禁用安装。 |

创建或对照快照前退出游戏并等 Steam 更新完毕。快照包含现有模组，不能替代备份。主动升级后可用 `snapshot after-update` 创建新基准。

## 验证范围

本机参考版本的 Steam 应用 ID 为 `816020`，构建号 `8523149`，程序含 UE 4.19 标记。6 个 V4 包的总索引均已加密。包尾信息不能证明补丁已加载。项目不分发游戏文件、密钥、修改版程序或第三方工具。

已验证 Movies 下 191 个独立的 `.uasset` 文件。UAssetGUI 1.1.0 将零长度文本表导成 `null`，直接重建会产生差异。仅当直接回读不一致且 `GatherableTextData` 为 `null` 时，检查器才尝试将它改为空数组 `[]`。191 份副本随后都与原哈希一致。可查阅 [UAssetAPI 读写实现](https://github.com/atenfyr/UAssetAPI/blob/v1.1.0/UAssetAPI/UAsset.cs)和[本地检查逻辑](../jfcp/toolchain.py)。

结果只适用于这些媒体样本。有任何差异都视为失败。[GBC 构建工具](GBC.zh-CN.md)独立处理共享动作文件，只做固定长度改动。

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

`pack` 输出到 `.local/builds/`，使用 V4 格式和 `../../../` 挂载点，附带文件哈希清单。输入变化会产生新的构建。它不会自动安装。只读检查、本机研究构建和移除有记录的旧包。Steam 签名版本已禁用安装。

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
