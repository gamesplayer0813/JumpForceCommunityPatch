# Jump Force 社区补丁

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

[快捷菜单](docs/MENU.zh-CN.md) · [玩家反馈清单](feedback/README.zh-CN.md) · [路线图](docs/ROADMAP.zh-CN.md) · [开发环境](docs/DEVELOPMENT.zh-CN.md) · [语言设置](docs/LANGUAGES.zh-CN.md) · [反馈问题](https://github.com/gamesplayer0813/JumpForceCommunityPatch/issues/new?template=combat-zh-CN.yml)

> **仅支持 Windows 11 x64 的 Steam 版，必须已拥有并安装游戏。**
>
> 本项目不提供游戏本体、任何游戏文件、DLC 或 DLC 角色解锁器。使用 DLC 角色需要你的 Steam 账号已拥有对应内容。

这是《JUMP FORCE》的非官方社区项目。优先处理强制破防（GBC），现有战斗问题修完并通过回归测试后，再考虑新角色。

[gamesplayer0813](https://github.com/gamesplayer0813) 负责项目方向、优先级和玩法取舍。**当前由 OpenAI Codex 承担开发工作**，包括工具、测试和文档，未来也可能有其他 AI 参与。

> **Steam 3.02 · 构建 `8523149`**。本机已有其他启动器，经 Steam 启动后已验证临时离线包能在游戏内生效。尚未验证纯原版启动器。请保留控制台直到清理完毕，不要手动复制生成的 PAK。

## 快捷菜单与 CAC 预设

按[安装说明](docs/MENU.zh-CN.md)准备后双击 [Launch-JFCP.cmd](Launch-JFCP.cmd)。选「离线对战」，勾选 GBC 实验并启动。照常选人后，剧情允许时自动打开柜台，无需走路。选「快捷菜单」可先进入游戏内菜单。「在线对战」用 Steam 启动，不加载临时补丁。

快捷菜单显示时会隐藏大厅背景，底层 3D 地图仍会加载。任务、商店、强化和 J 技能鉴赏使用原版界面。启动器可按 CAC 保存、切换配招和外观，也可组合为一套。游戏内直接换人和自动穿戴尚未实现。

[缩短开场影片](docs/MENU.zh-CN.md) · `python -m jfcp intro status` · `python -m jfcp intro restore`

**固定条件练习**。选「离线对战」，在确认框中切换「离线模式」。GBC 用 3 对 1 测换人和援护，阿斯塔用 1 对 1 测追踪。先选 A 组，再单独启动 B 组。「准备 A/B 记录表」仅生成并核验本地包和空表，不启动游戏。[练习步骤](docs/MENU.zh-CN.md#practice) · 新场次待实测。

[GBC 自动测试](docs/BATTLE.zh-CN.md) · 双击 [Check-GBC.cmd](Check-GBC.cmd) 跑六组本地模拟，无需启动游戏。[Arm-GBC.cmd](Arm-GBC.cmd) 用于先进入离线大厅、再锁屏的实机压制测试。锁屏直接启动仍未取得完整对局结果。

## 修复顺序

1. **强制破防（GBC）**。在破防攻击命中前，如果防守方还被前一次防御硬直锁住，就不能被破防。恢复行动后，正常蓄力破防依旧有效。换人、援护、同角色压制都用同一判定。
2. **阿斯塔的 Black Meteorite**。优先复现贴身、墙边和小幅高低差导致的异常打空。保留原有射程和有效闪避，先区分追踪、碰撞、受身和演出触发问题。
3. **其他战斗异常**。一次验证一项，保留复现步骤、修复前后记录和回滚方法，防止后续改动让旧问题重现。

## 语言设置

工具和离线记录表提供简体中文、繁体中文、英文和日文。记录表右上角可直接切换。命令行示例为 `python -m jfcp --lang zh-CN doctor`，也可以指定 `zh-TW`、`en` 或 `ja`。

Steam 可选英文、简中和繁中。要试用日文菜单与字幕，先在 Steam 将本游戏设为 **English**，再在启动确认框选「日本語」。已在游戏里看到日文界面，部分标签仍为英文，剧情字幕尚未全程验证。配音不变。详见[语言说明](docs/LANGUAGES.zh-CN.md)。

## 参与测试

先查阅[按优先级整理的投诉和建议](feedback/README.zh-CN.md)。每项附证据、判断和下一步。在本机打开 [feedback/index.html](feedback/index.html) 可以筛选、重排并私下保存决定。收录不代表采纳。

下载或克隆仓库后，在本机打开 [playtest/index.html](playtest/index.html)，保留同目录的脚本和样式。无需注册或安装依赖。

- 填写 Steam 构建号、双方阵容、场地、帧率和已有模组。参考版本填 A，另行测试的候选版本填 B，未测试时留空。
- 先测 `GBC-06` 正常蓄力破防，再测 `GBC-01` 技能换人。用同一连段对照 `GBC-04` 硬直末帧和 `GBC-05` 恢复行动首帧。无法判断时记为「存疑」。
- 阿斯塔先测 `AST-07` 平地对照，再测贴身、墙边与高低差。左右方向、不同连段和不同站位分开存档。
- 点击结果按钮只记录一次观察，不会读取游戏。保存 JSON 可继续记录。导出 Markdown 报告后先检查是否含私人信息，再决定是否分享。请勿上传游戏资源、密钥或存档。

## 开发环境

Windows 11 x64 需要 Python 3.11 或更新版本，资源检查另需 .NET 8 桌面运行时 x64。进入仓库目录后运行以下命令。

```powershell
python -m pip install -r requirements-menu.txt
python -m jfcp setup
python -m jfcp doctor
python -m jfcp survey
python -m jfcp probe
python -m jfcp snapshot
```

自动识别失败时可用 `python -m jfcp setup --game "D:\SteamLibrary\steamapps\common\JUMP FORCE"` 指定实际路径。首次快照会读取整个游戏安装目录，之后用 `python -m jfcp verify` 核对文件变化。快照记录当前状态，不能代替备份，也不能证明安装是原版。

`survey` 只筛查散装文件。参考版本的 `Movies/SkillAsset` 中 170 个资源都引用了 MP4，不能把它们当成技能参数。如果有获准使用的独立资源，可将副本按原有相对路径放进 `.local/exports/`，再用 `python -m jfcp survey --exports` 检查类型和配套文件。报告位于 `.local/reports/exports.json`，类型标记只提供调查线索。

## GBC 实验

`python -m jfcp gbc charge` 核对蓄力判定。`python -m jfcp offline build --guard` 只生成本机包，`python -m jfcp offline play --start offline --guard` 启动一轮离线测试。详见 [GBC 测试记录](docs/GBC.zh-CN.md)。

**受控测试已通过一组。** 对持续防御的电脑，单独满蓄力能破防，第一拳被挡后立即接满蓄力不能破防，留出收招时间后又能正常破防。测试用脚本固定了时序。换人、援护和恢复首帧仍需实测。测 GBC 时先关闭阿斯塔追踪。生成的包只可留在本机。

## 许可与署名

本项目原创内容可自由使用、修改、销售和再发布，也允许用于闭源项目。对外分享本作品或包含、改编其内容的作品时，请在**鸣谢、说明页或 README** 中明确署名 **gamesplayer0813**，例如

> Jump Force Community Patch by gamesplayer0813

私用无需公开署名。无需另行署名 AI。完整条款见[自定义署名许可](LICENSE)。游戏资源、商标和第三方工具仍归各自权利人所有。

[许可中文译文](docs/LICENSE.zh-CN.md)
