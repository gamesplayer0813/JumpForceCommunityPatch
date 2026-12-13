# Jump Force 社区补丁

[English](README.md) · [开发路线图](docs/ROADMAP.md) · [开发环境说明](docs/DEVELOPMENT.md) · [提交战斗问题](https://github.com/gamesplayer0813/JumpForceCommunityPatch/issues/new?template=combat.yml)

这是面向《JUMP FORCE》PC 版的非官方社区项目。先处理能稳定复现的战斗问题，现有问题修完并通过回归测试后，再考虑新角色。

[gamesplayer0813](https://github.com/gamesplayer0813) 负责项目方向、优先级和玩法取舍。**当前由 OpenAI Codex 承担开发工作**，包括工具、测试和文档，未来也可能有其他 AI 参与。

> **目前提供开发工具和双语测试记录表。还没有可安装的战斗补丁，GBC 和阿斯塔大招追踪也尚未在游戏内验证修复。**

## 修复顺序

1. **强制破防（GBC）**。在破防攻击命中前，如果防守方还被前一次防御硬直锁住，就不能被破防。恢复行动后，正常蓄力破防依旧有效。换人、援护、同角色压制都用同一判定。
2. **阿斯塔的 Black Meteorite**。优先复现贴身、墙边和小幅高低差导致的异常打空。保留原有射程和有效闪避，先区分追踪、碰撞、受身和演出触发问题。
3. **其他战斗异常**。一次验证一项，保留复现步骤、修复前后记录和回滚方法，防止后续改动让旧问题重现。

## 参与测试

下载或克隆仓库后，在本机打开 [playtest/index.html](playtest/index.html)，保留同目录的脚本和样式。无需注册或安装依赖。

- 填写 Steam 构建号、双方阵容、场地、帧率和已有模组。参考版本填 A，候选补丁尚未出现时留空 B。
- 先测 `GBC-06` 正常蓄力破防，再测 `GBC-01` 技能换人。用同一连段对照 `GBC-04` 硬直末帧和 `GBC-05` 恢复行动首帧。无法判断时记为「存疑」。
- 阿斯塔先测 `AST-07` 平地对照，再测贴身、墙边与高低差。左右方向、不同连段和不同站位分开存档。
- 点击结果按钮只记录一次观察，不会读取游戏。保存 JSON 可继续记录。导出 Markdown 报告后先检查是否含私人信息，再决定是否分享。请勿上传游戏资源、密钥或存档。

## 开发环境

Windows x64 需要 Python 3.11 或更新版本，资源检查另需 .NET 8 桌面运行时 x64。进入仓库目录后运行以下命令。

```powershell
python -m jfcp setup
python -m jfcp doctor
python -m jfcp survey
python -m jfcp probe
python -m jfcp snapshot
```

自动识别失败时可用 `python -m jfcp setup --game "D:\SteamLibrary\steamapps\common\JUMP FORCE"` 指定实际路径。首次快照会读取整个游戏安装目录，之后用 `python -m jfcp verify` 核对文件变化。快照记录当前状态，不能代替备份，也不能证明安装是原版。

`survey` 只筛查散装文件。参考版本的 `Movies/SkillAsset` 中 170 个资源都引用了 MP4，不能把它们当成技能参数。如果有获准使用的独立资源，可将副本按原有相对路径放进 `.local/exports/`，再用 `python -m jfcp survey --exports` 检查类型和配套文件。报告位于 `.local/reports/exports.json`，类型标记只提供调查线索。

工具、路径配置、快照和本地打包结果都放在 Git 忽略的 `.local/`。工具不会启动游戏、改动游戏文件或操作反作弊组件。V4 打包和媒体资源验证通过，也只代表这些步骤可用。战斗资源定位、实际加载和游戏内验证还要分别完成。

## 许可与署名

本项目原创内容可自由使用、修改、销售和再发布，也允许用于闭源项目。对外分享本作品或包含、改编其内容的作品时，请在**鸣谢、说明页或 README** 中明确署名 **gamesplayer0813**，例如

> Jump Force Community Patch by gamesplayer0813

私用无需公开署名。无需另行署名 AI。完整条款见[自定义署名许可](LICENSE)。游戏资源、商标和第三方工具仍归各自权利人所有。
