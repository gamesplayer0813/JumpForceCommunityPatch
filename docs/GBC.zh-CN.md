# 第一阶段 · 强制破防（GBC）

[English](GBC.md) · [简体中文](GBC.zh-CN.md) · [繁體中文](GBC.zh-TW.md) · [日本語](GBC.ja.md)

[首页](../README.zh-CN.md) · [开发环境](DEVELOPMENT.zh-CN.md) · [实战计划](ROADMAP.zh-CN.md)

**实验功能**。仅适用于已拥有并安装 Windows 11 x64 Steam 版 JUMP FORCE 的玩家，应用 ID `816020`，构建号 `8523149`。不提供游戏文件、DLC、角色解锁器、密钥或现成游戏包。请勿分享本机生成的 PAK。

## 要验证的假设

如果前一次防御仍限制行动，蓄力攻击不能破防。防守方刚恢复行动，正常破防应立即恢复。

两条路径会进入同一破防动作，只有一条看起来检查了防守方的前一个动作。候选版本让两条路径都做该检查。**前一个动作只是近似指标**。防御受击动作结束前可能已能行动，换人或援护也可能在硬直尚未结束时替换动作。任一情况都会推翻本方案的假设。

| 检查项 | 证据 |
| --- | --- |
| 战斗数据 | 从本机 Steam 更新包读取并校验五个共享和 73 个角色明文条目。 |
| 改动范围 | 在一个 6,684 字节的动作中改了 26 字节。其余 392 个共享动作、攻击表和原始资源头均不变。 |
| 判定模型 | 48 种组合中 3 种不同，均为前一动作是 2 且原本满足破防条件。 |
| 打包 | 已生成并回读只有一个导出文件的 V4 包。 |
| 安装 | 已在本机 Steam 安装上临时部署、回读和移除。3,474 个原始文件与起始快照一致。 |
| 游戏内 | 仍需验证实际加载、稳定复现、正常破防和硬直边界。 |

## 哪些攻击需要对照

[只读检查](../jfcp/gbc_coverage.py)分别统计防御反应类型 5 和 `guardStunType`。73 张角色表的 5,944 行中，有 1,444 行同时满足类型 5 和编号 0。另有 5 行属于类型 5 却未用编号 0，10 行属于其他类型却用了编号 0。共享攻击表的 48 行类型 5 记录中，只有 1 行用了编号 0。行数不能当作独立招式数或实战发生次数。

报告中的 `attack_coverage` 分组列出表名和例外行号。考虑调整整表前，先核对这些对照。编号或时长数值本身不能证明命中瞬间防守方仍然无法行动。实验保留所有攻击表与硬直表。

## 本机复现

按照[开发环境](DEVELOPMENT.zh-CN.md)安装工具并退出游戏，单独备份存档。快照只保存哈希。已有初始快照时，用 `verify` 代替重复创建。

```powershell
python -m jfcp doctor
python -m jfcp snapshot
python -m jfcp gbc inspect
python -m jfcp gbc build
```

`inspect` 核对 Steam 清单、主程序、包信息和78 个条目哈希，摘要写入 `.local/reports/gbc-inspect.json`。`build` 还会校验整个源包，生成 `.local/builds/JFCP_GBC_2_P.pak` 和 `.local/reports/gbc.json`，均不会改动游戏目录。

### 先验证加载

在离线训练中观察无输入时的待机姿势，记下角色与站姿，退出游戏。

```powershell
python -m jfcp gbc build --load-check
python -m jfcp gbc install --load-check
```

[加载检查包](../jfcp/load_check.py)采用相同的覆盖路径，只修改 `common_000_stand.flw` 中三个引用，让共享待机动作使用现有防御循环。**不包含 GBC 改动**。同一角色不按任何键观察，不记录战斗成绩。

退出后执行 `python -m jfcp gbc remove`，重测原始站姿。如果仅在检查包下发生变化，就有证据支持覆盖包被加载。部分角色有独立的待机动作，请至少尝试两个基础角色。都不变时应记录「加载未确认」，不能直接断定 GBC 方案无效。

### 验证候选包

先在没有实验包的环境中记录 A 组。退出游戏，执行下列命令核对源文件、重新构建并在 `JUMP_FORCE/Content/Paks/~mods/` 下新增一个文件。

```powershell
python -m jfcp gbc install
```

保留 `.local/gbc-install.json` 直到移除。检测到其他 PAK、游戏仍在运行或目标已存在时会拒绝安装。工具不覆盖原始文件，不生成签名，不修改启动器、反作弊或 DLC 权限。**只做离线测试**。游戏拒绝加载时请退出并移除实验包。

```powershell
python -m jfcp gbc remove
python -m jfcp verify
```

两种实验包互斥。移除前检查安装记录、包类型和哈希，拒绝处理未知或已改动的文件。记录丢失时，关闭游戏，按文末 SHA-256 核对 `JUMP_FORCE/Content/Paks/~mods/` 下的文件，只把已确认的实验文件移出游戏目录。不要替换或移除原版 `pakchunk` 或 `.sig` 文件。

## 数据位置

`pakchunk0-WindowsNoEditor_1_P.pak` 中有可直接读取的 UE 资源注册表。`J5BinderAsset` 条目指向分块 0 的 `/Game/Game/`。V4 目录总索引已加密。读取器不访问该索引，只读取下面已确定位置的未加密 zlib 记录，检查块边界和哈希后在内存中解析 BNDFLL。

| 资源包 | V4 记录位置（字节） | 关键成员 | 发现 |
| --- | ---: | --- | --- |
| `common_action` | 1,798,623,593 | `common_attack.prm` | 1,445 条攻击中有 48 条 `guardType = 5`，包括满蓄力攻击和满蓄力重击。 |
| `common_action_flow` | 1,798,922,617 | `common_002_guard_hit.flw` | 共享防御反应图的两条路径都指向动作 123。 |
| `common_action_flow_debug` | 1,799,313,785 | `common_002_guard_hit.fld` | 编辑器标签和对应的节点编号。 |
| `common_battle` | 1,799,569,769 | `BattleGuardType.prm` | 6 种反应。类型 5 对应破防入口和帧事件 `91000046`。 |
| `common_prmdef` | 1,799,840,105 | `BattleCharacterAttack.prmdef` | 每行 208 字节，`guardType` 在行内第 100 字节偏移处，宽度 32 位。 |

位置只适用于该构建的只读源记录。覆盖路径为 `JUMP_FORCE/Content/Game/common_action_flow.uexp`，长度保持 2,313,381 字节，继续使用已安装的 `.uasset`。单独覆盖配套文件能否生效仍待实测。

`_0_P` 和 `_1_P` 两次更新的容器不同，但防御受击动作完全一致。工具固定选择 `_1_P`。批量改掉 48 条类型 5 会误伤正常破防，实验不修改这些记录。

## 为什么要检查两条路径

动作 2 中第六个入口（索引 5）连接节点 11。输出端口 47 和 48 都到节点 1，该节点引用 `common_123_guard_break.flw`。端口 49 是非破防出口。393 个共享动作中只发现这一处直接引用动作 123。仍可能有原生程序或角色专用逻辑。

根据待机和连段图推测前一动作条件。待机图中标注为格挡后的路径检查动作 2。第一条破防路径用相同的条件编号和参数，但反向标记不同。两条路径的时机和援护检查相同，运行时含义尚待确认。

| 端口 | 原条件 | 候选条件 |
| --- | --- | --- |
| 47 | 两个时机条件、援护条件、前一动作不是 2、对手动作不是 46 或 96 | 保留时机、援护、前一动作和对手动作 46 的检查，去掉 96 的排除项 |
| 48 | 两个时机条件和援护条件 | 另外检查前一动作不是 2 |
| 49 | 原非破防出口 | 保持不变 |

当共享条件成立时，第二条路径已允许对手动作 96（跳跃蓄力）。在按顺序尝试且没有副作用的模型中，第一条路径对 96 的额外排除不改变最终目的地。复用这一位置后，条件从 6＋3 改为 5＋4，仍是 9 条连续且互不重叠的记录，参数总长度不变。跳跃攻击可能改走另一条路径，必须单独验证。如果路径选择本身有副作用，模型就不完整。

[模型检查](../jfcp/guard_flow.py)比较两种时机条件、援护、前一动作和三类对手动作（46、96、其他）。48 种模拟组合与攻击表恰好有 48 条破防记录是两件事，不代表实测次数。

## 离线验收

1. `GBC-06` 对照地面、重击和跳跃蓄力，记录正常伤害和资源变化。
2. `GBC-01` 用多段技能加换人。[社区案例](https://www.reddit.com/r/jumpforce/comments/hwate5/)提到龟派气功，仅作复现线索。另测援护、同角色压制和多段重叠。
3. 对照按住防御和同一时机尝试行动的结果，检查 `GBC-04` 硬直末帧和 `GBC-05` 恢复首帧。破防、资源变化、演出分别记录，无法确认的记为存疑。
4. 候选版复现相同输入和间距，移除后再测参考版，最后核对快照。能够启动不等于已读取覆盖包。

如有正常破防失效、恢复后仍被保护、硬直中仍能破防或新增资源和动画异常，拒绝该候选版。报告不要包含存档、个人姓名、原始数据或本机路径。

## 可复现性

[版本信息](../jfcp/combat.py)和[构建器](../jfcp/gbc.py)固定输入和 repak 0.2.3 的预期输出。持续集成只用模拟数据。`python -m unittest discover -s tests -p steam_check.py -v` 可用本机数据在临时目录验证两个包的构建、回读和移除。

| 本机文件 | 预期 SHA-256 |
| --- | --- |
| `JFCP_GBC_2_P.pak` | `c35e8253c7951a458790be36fe12224aff8032829f2ee2199f3a878977dbb277` |
| `JFCP_LoadCheck_2_P.pak` | `9c5bda366569d92c91cab066125c8e06a3b3fc7af9cc4eb6d760c024b832b767` |

参考 [repak 条目结构](https://github.com/trumank/repak/blob/v0.2.3/repak/src/entry.rs)、[Jump Force BNDFLL 工具](https://github.com/Olganix/jumpforceTool)和 [Epic 的 UE4 通用补丁说明](https://dev.epicgames.com/documentation/unreal-engine/how-to-create-a-patch-platform-agnostic?application_version=4.27)。这些说明不能代替当前构建的游戏内实测。
