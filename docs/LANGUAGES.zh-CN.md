# 语言设置

[English](LANGUAGES.md) · [简体中文](LANGUAGES.zh-CN.md) · [繁體中文](LANGUAGES.zh-TW.md) · [日本語](LANGUAGES.ja.md)

[首页](../README.zh-CN.md) · [开发环境](DEVELOPMENT.zh-CN.md) · [测试记录表](../playtest/index.html)

**补丁命令仅支持 Windows 11 x64，必须已拥有并安装 Steam 版 JUMP FORCE。** 工具、记录表和游戏文字可以各自选择不同的语言。

| 语言 | JFCP 代码 | 游戏设置 | 本机 STXT 标记 |
| --- | --- | --- | --- |
| 英文 | `en` | `en` | EN |
| 简体中文 | `zh-CN` | `zh-Hans` | CN |
| 繁体中文 | `zh-TW` | `zh-Hant` | TW |
| 日文 | `ja` | `ja` | JA |

## 工具和记录表

命令行默认跟随 Windows 显示语言，无法匹配时使用英文。`--lang` 优先于环境变量 `JFCP_LANG`，`auto` 表示跟随系统。例如，`python -m jfcp --lang ja text preview en` 用日文显示游戏文字切换为英文的预览。在 PowerShell 中执行 `$env:JFCP_LANG = "zh-TW"` 可将当前会话的工具语言设为繁体中文。

记录表首次打开时跟随浏览器语言。右上角手动选择后，浏览器会在允许本地存储时记住选择。界面与 Markdown 报告同步切换。JSON 保留原有场景编号、结果和玩家备注，可直接导入旧记录。

## 本机文字对照

按[启动器说明](MENU.zh-CN.md)配置好 [Launch-JFCP.cmd](../Launch-JFCP.cmd)，打开后选择「文字对照」。选择「菜单与物品」「大厅与剧情」「角色台词」或「试玩台词」，可以输入四种语言中任意一种的词语或台词片段。剧情结果可能含剧透。

工具按需读取已核验安装包中的一个类别，按表名和条目编号对齐四种语言。完全匹配优先，超过八条时可输入更长的片段。查找时忽略大小写、空格、换行和全角半角差异，显示时保留原文。空项会明确标出。本机服务只在内存保留当前类别，不记录搜索历史，也不导出游戏文字。

此功能供手动查阅。它不识别屏幕，不会切换游戏内菜单、实时字幕或配音。

## 游戏菜单和字幕

游戏文字请在退出游戏后通过 **Steam 库 → JUMP FORCE → 属性 → 通用 → 语言** 切换。已在 Steam 3.02 的标题画面验证英文、简中与繁中。日文未列为可选界面语言。

**临时离线文字**适用于构建 `8523149`。先在 Steam 把本游戏设为 **English**。打开 [Launch-JFCP.cmd](../Launch-JFCP.cmd)，选离线目的地，在启动确认框选择跟随 Steam（英文）、简中、繁中或日文。菜单和字幕在这次启动时一起切换。日文也可以这样启动

```powershell
python -m jfcp offline play --start home --text ja
```

其他选项为 `--text zh-CN`、`--text zh-TW`、`--text steam`。英文容器空间足够放下三种其他语言，非英文底本可跟随 Steam。会话不改 Steam 设置、配音、地区或 INI。退出后等待清理即可恢复底本。旧版 INI 实验需单独还原。

**实机结果**显示标题、选人、技能名称、大厅标签、离线柜台和训练规则均出现日文。部分状态栏仍为英文。剧情字幕和字形还需全程核验。下方 INI 命令属于独立诊断。

Steam 设为简中时，分别测试 `Language=ja`、`-language=ja`、`-language=en` 和 `-language=zh-Hant`，标题都仍为简中。退出后游戏将 INI 文件还原成修改前的内容。以下命令仅供实验。`text status` 会区分用户选择和已挂载的语言。两次通过 Steam 成功换语时，已挂载值仍是旧值。若配置已经与备份逐字节相同，还原命令只清理过期记录，不重写配置。

1. `python -m jfcp text status` 显示 Steam 语言和用户设置，两者都不能单独证明游戏中实际显示的语言。
2. `python -m jfcp text audit` 检查本机语言表，只把统计和语言标记写入 `.local/reports/text-audit.json`。
3. `python -m jfcp text preview ja` 只做预览。把 `ja` 换成表中任一代码即可。
4. 退出游戏后运行 `python -m jfcp text set ja`，再从 Steam 启动游戏。工具不会代为启动。
5. 再次退出游戏后可换成其他语言，或运行 `python -m jfcp text restore` 还原。还原前请保留 `.local/game-text/restore.json`，不要上传。

工具只管理 `%LOCALAPPDATA%\JUMP_FORCE\Saved\Config\WindowsNoEditor\GameUserSettings.ini` 中 `[Internationalization]` 下的 `Language`。首次修改会备份原设置，连续切换也能一次恢复。还原会保留后来改过的其他选项。如果语言键已被其他程序改动，工具会拒绝覆盖，请先检查当前设置和备份。备份含私人设置。

`Culture`、`Locale`、音频设置、Steam 偏好、存档、DLC 和原始游戏包均保持不动。[Epic 的 UE4 语言与地区说明](https://dev.epicgames.com/documentation/en-us/unreal-engine/managing-the-active-culture-at-runtime?application_version=4.27)介绍了这些独立设置。游戏自身仍可能覆盖 UE4 的通用偏好。

## 资源核对和限制

每种语言都有 515 张表，其中系统文字 112 张、大厅和剧情 303 张、角色台词 94 张、试玩台词 6 张。四种版本的 40,544 个条目编号一致，12,788 项在各版本中均为空。不能仅凭空项认定缺少翻译。

| 版本 | 非空条目 | 其他版本有文字而此版本为空 | 系统菜单 |
| --- | ---: | ---: | ---: |
| EN | 27,627 | 129 | 120/120 |
| CN | 27,574 | 182 | 120/120 |
| TW | 27,584 | 172 | 120/120 |
| JA | 27,728 | 28 | 120/120 |

[会话构建器](../jfcp/game_overlay.py)读取本机四类文字，按编号对齐并逐条回读。日文用已有对应句和技能名补了 10 处空缺。简繁中文各补 120 个外观编号和 3 条社区译文。回退英文的条目都在系统表里，涉及平台信息、占位内容和声明，日文 9 条、简中 40 条、繁中 30 条。每种语言的两项字体引用无法保证所有字形完整。

[Steam 语言表](https://help.steampowered.com/en/wizard/HelpWithGameTechnicalIssue?appid=816020)分别列出界面语言和日语配音。日文菜单是社区实验。JFCP 不分发原版文字或语音文件。

依次检查标题画面、系统菜单、大厅对话、开启字幕的配音场景和战斗台词，记录缺字、溢出、回退语言和配音变化，再还原对照。如果游戏忽略该偏好，可使用 [Steam 的单个游戏语言选项](https://help.steampowered.com/zh-cn/faqs/view/4984-C127-121D-B3F2)选择正式支持的语言。无需改 Steam 清单或账号地区。
