# GBC 自动对战测试

[English](BATTLE.md) · [简体中文](BATTLE.zh-CN.md) · [繁體中文](BATTLE.zh-TW.md) · [日本語](BATTLE.ja.md)

[安装说明](MENU.zh-CN.md) · [判定原理和手动复测](GBC.zh-CN.md) · [开发环境](DEVELOPMENT.zh-CN.md)

限已拥有并安装 Steam 版 JUMP FORCE 的 Windows 11 x64 客户端，构建号 `8523149`。先完成安装说明里的环境准备。仅在离线模式使用。不要分享临时游戏包、日志、存档或游戏文件。

## 当前验证结果

2026-12-14 在已有备用启动器的电脑上，从锁屏状态通过 Steam 启动了三次。游戏主进程都打开了临时包，三次都没有收到大厅脚本回调。保留原片头并传入 `-unattended` 的一轮也没有进入可验证的对战。现有信息无法区分标题或选人等待与游戏内 Lua 文件接口不可用。**从锁屏直接进入对战尚未跑通，已确认实战结果为 0 场。** 先进入大厅再锁屏的入口已通过模拟，待实机确认。

## 无需打开游戏的回归测试

双击 [Check-GBC.cmd](../Check-GBC.cmd)，或在仓库根目录运行以下命令。第一、二行任选其一，第二行还要求每次采样都处于锁屏状态。最后一行只重新生成汇总。

```powershell
.\.venv\Scripts\python.exe -m jfcp battle check
.\.venv\Scripts\python.exe -m jfcp battle check --locked
.\.venv\Scripts\python.exe -m jfcp battle report
```

程序读取已校验的本机 Steam 数据，生成六个临时包，回读动作流程和 Lua，给游戏回调提供模拟输入。每组都核对一次性开战许可、内存记录与实际磁盘记录。不会启动 Steam、部署到游戏目录、读取存档或接管桌面。

| 场景 | A 原版防御规则 | B 候选规则 |
| --- | --- | --- |
| `neutral` 单独地面满蓄力 | 破防 | 破防 |
| `pressure` 第一拳被挡后立即接满蓄力 | 破防 | 保持防御 |
| `recovered` 第一拳被挡后完整收招再攻击 | 破防 | 破防 |

锁屏下六组模拟均符合预期。另从候选包核对 68 张攻击表的 142 条首段改动。155 条满蓄力时间轴有 145 条能配对，10 条未配对。模拟假定接触成立、破防检查处于有效时间窗内，并用前一个动作代表硬直。它无法确定玩家真实可行动首帧，也没有验证换人和援护。见 [GBC-01 和 GBC-02](GBC.zh-CN.md#practice)。

## 在游戏里试一场

[Arm-GBC.cmd](../Arm-GBC.cmd) 启动 B 组连续压制测试。请先退出其他游戏会话。照常通过标题、选择角色并进入**离线大厅**。看到控制台提示大厅就绪后，手动按 Win + L。工具只读取 Windows 的锁定状态，不会锁屏、解锁、输入密码、按键、点击或模拟手柄。新手剧情、安装未完成或连接大厅服务器时不会请求开战。

```powershell
.\.venv\Scripts\python.exe -m jfcp battle run --variant B --case pressure --wait-for-lock --timeout 420
.\.venv\Scripts\python.exe -m jfcp battle run --variant A --case neutral --locked
.\.venv\Scripts\python.exe -m jfcp battle suite --locked
```

- `run` 默认单独运行 A 组 `neutral`。`--wait-for-lock` 在收到大厅就绪和锁定信号后才发出一次许可。`--locked` 要求启动前已锁定，测试过程中检测到解锁将不计为锁屏成功。两项互斥。
- `suite` 每个条件分别启动 A、B，一次一局。遇到无法判定的场次即停止，避免反复启动。默认等待主进程 120 秒，再等大厅 240 秒。`--timeout` 调整后者，允许 45 至 600 秒。`--short-intro` 可选，需要另装片头依赖。
- 测试使用纽约场地，悟空对防御型贝吉达，单局 25 秒，经验和金币设为零。脚本在待机后进入指定动作，跳过手动按键蓄力。切勿用该临时包进入普通对战或联机。
- 启动前备份已落盘的存档。退出时只向本次启动且路径、会话、进程身份一致的游戏请求正常关闭，不强制结束。若游戏仍在运行，请保留控制台，正常退出游戏。中断后先关闭游戏，再运行 `python -m jfcp offline restore`。游戏自身的自动保存仍可能发生，工具不覆盖存档。

## 查看证据

汇总位于 `.local/reports/gbc-auto/summary-zh-CN.md`。每次检查使用独立目录。资源模拟写入 `checks.json`，实机尝试写入 `result.json` 和 `events.log`。锁屏按间隔采样。读取包、进入大厅、请求开战和实际观察到结果分别记录。

只有记录到本轮许可、规定的出招顺序、正向结果信号、返回大厅和清理成功才会判定实机结果。训练 AI 保留原防御回调。动作 123 或其结束信号 174 表示破防，非破防出口后的信号 175 表示保持防御。信号动作只用于测试，可能影响后续画面。AI 回调序号不能当作帧数。没有观察到破防不能推断防住。无信号、顺序不符、相互矛盾或中断时请保留“无法判定”。

命令行退出码 0 表示所选检查完成且符合预期，1 表示未完成、无法判定、实测不符或环境错误。查看报告本身不会重跑对局。

[Windows 会话状态字段](https://learn.microsoft.com/en-us/windows/win32/api/wtsapi32/ns-wtsapi32-wtsinfoex_level1_w)用于判断锁定状态。[文件占用查询](https://learn.microsoft.com/en-us/windows/win32/api/restartmanager/nf-restartmanager-rmgetlist)只核对本机测试进程对指定文件的访问。
