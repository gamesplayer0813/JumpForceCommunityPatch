# Phase 1 · Guard Break Cheese

[English](GBC.md) · [简体中文](GBC.zh-CN.md) · [繁體中文](GBC.zh-TW.md) · [日本語](GBC.ja.md)

[Home](../README.md) · [Playtest plan](ROADMAP.md#gbc-decision-rule)

**Experimental.** You must already own and install the Windows 11 x64 Steam version of JUMP FORCE. The current profile targets Steam app `816020`, build `8523149`. No game files, DLC, character unlockers, keys or prebuilt game packages are provided. Do not share the generated PAK.

> **Steam 3.02 runtime result** — An unsigned menu PAK crashed the client before Lua ran. Loose files left the normal title and 3D lobby unchanged. The toolkit blocks unsigned installs, including GBC and the pose diagnostic. Do not copy generated PAKs into your game. If you installed an older experiment, close the game and run its matching `python -m jfcp menu remove` or `python -m jfcp gbc remove` command.

## What the experiment tests

A charged attack should never break guard if an earlier block still prevents action. Once the defender can act, the ordinary guard-break decision should apply immediately.

We found two paths to the same guard-break action. Only one appears to check the defender’s previous action. Our candidate applies that check to both paths. **The previous action is an approximation.** A defender might be free to act before the guard-hit action ends, or an assist or switch might replace the action while a lock is still active. Either observation would disprove this approach.

| Check | Evidence |
| --- | --- |
| Steam combat data | Five shared and 73 character-specific plain exports read from the local update package. |
| Edit scope | 26 bytes changed in one 6,684-byte flow. All 392 other shared flows, attack tables and the original package header remain unchanged. |
| Decision model | 48 combinations compared. Three differ, all with prior flow 2 and an otherwise eligible break. |
| Packaging | A V4 package containing one export was built and read back. |
| Deployment | Temporary installation, read-back and removal tested against a local Steam installation. The original 3,474 files matched the starting snapshot. |
| Gameplay | In-game mounting, a reproducible locked break, normal breaks and the recovery boundary still need testing. |

The separate `independent_lock_model` assigns both possible lock states to each of the 48 cases. It finds three hypothetical missed protections when an action changes before recovery, and three hypothetical false protections when the action remains after recovery. These six counterexamples describe the proxy's limits. They are not observations, a rate of failure or proof that all states can occur in play.

## Which attacks need a control case?

The [read-only survey](../jfcp/gbc_coverage.py) compares guard reaction type 5 with the separate `guardStunType` selector. In 73 character tables, 1,444 of 5,944 attack rows pair type 5 with selector 0. Another 5 type-5 rows omit it and 10 other reaction rows use it. In the shared table only 1 of 48 type-5 rows uses selector 0. This is a count of data rows, not unique moves or occurrences in play.

The report separates both sets under `attack_coverage` and lists the mismatches by table and row ID. Check these cases before changing a table-wide value. Neither the selector nor a raw duration establishes that a defender is still locked at impact. The experiment leaves the attack and stun tables intact.

## Check character-specific reactions

The cached first-block index lists 104 plain flow records for 63 actor IDs in this update. It includes `chr1960_002_guard_hit.flw` and `chr1970_002_guard_hit.flw` at record offsets 1,781,076,345 and 1,783,167,353. The names alone do not establish whether those actors are playable or use these flows instead of the shared one. Ten of the 73 attack-table IDs have no flow in this index.

With the game closed, `python -m jfcp gbc actors` checks the complete 2.53 GB source archive once, reads only the indexed plain records and writes `.local/reports/gbc-actors.json`. It never builds or installs a package. Check `unclassified` and `attack_ids_without_indexed_flow` before interpreting any absence. Each finding distinguishes a named guard reaction, byte identity with the shared reaction, numeric target 123 and the prior-action exclusion on each forward port. A numeric target alone cannot establish which namespace the game resolves at runtime. The full actor scan needs verification on the installed build.

## Reproduce locally

Install the [development tools](DEVELOPMENT.md) and close the game. Back up saves separately. `snapshot` is a list of hashes, not a save backup. If you already have an initial snapshot, run `verify` instead of creating it again.

```powershell
python -m jfcp doctor
python -m jfcp snapshot
python -m jfcp gbc inspect
python -m jfcp gbc build
```

`inspect` checks the Steam manifest, shipping binary, package metadata and all 78 export hashes. It writes a summary to `.local/reports/gbc-inspect.json`. `build` also checks the entire source PAK and generates `.local/builds/JFCP_GBC_2_P.pak` with a private report in `.local/reports/gbc.json`. Both commands leave the game untouched.

No supported deployment path has been confirmed. The locally generated loading diagnostic and GBC data were checked in disposable directories only during this run. Do not try to force these packages into a live installation. Retain the receipt and use `python -m jfcp gbc remove` if an old build was installed. The shared and character-specific action surveys are read-only.

## Data map

The latest local `pakchunk0-WindowsNoEditor_1_P.pak` contains an unencrypted asset registry record. Its `J5BinderAsset` entries place these packages under `/Game/Game/` in chunk 0. The V4 directory index itself is encrypted. The reader does not open it. It reads only the pinned, unencrypted zlib data records below, validates block bounds and hashes, then parses the BNDFLL member tables in memory.

| Package | V4 record position in bytes | Relevant member | Observation |
| --- | ---: | --- | --- |
| `common_action` | 1,798,623,593 | `common_attack.prm` | 1,445 shared attack rows. 48 have `guardType = 5`, including fully charged smash and heavy smash. |
| `common_action_flow` | 1,798,922,617 | `common_002_guard_hit.flw` | Shared guard reaction graph. Both break edges target action 123. |
| `common_action_flow_debug` | 1,799,313,785 | `common_002_guard_hit.fld` | Editor labels and matching node IDs for the guard reaction graph. |
| `common_battle` | 1,799,569,769 | `BattleGuardType.prm` | Six reaction types. Type 5 corresponds to the break entry and frame event `91000046`. |
| `common_prmdef` | 1,799,840,105 | `BattleCharacterAttack.prmdef` | Attack stride 208 bytes. `guardType` is a 32-bit field 100 bytes into each row. |

These positions identify **read-only source records** for this exact build. The builder never edits the original PAK. The UE asset name maps to the candidate override `JUMP_FORCE/Content/Game/common_action_flow.uexp`. Its length stays at 2,313,381 bytes, so the experiment keeps the installed companion `.uasset`. This sidecar-only loading assumption must be tested in the game.

The guard-hit member is identical in the installed `_0_P` and `_1_P` updates, even though the enclosing bundles differ. The profile always selects `_1_P`. An attack-table edit to turn every type 5 into another type would also disable legitimate charged breaks. The candidate leaves those 48 rows intact.

## Why two edges matter

In flow 2 the sixth entry (index 5) leads to node 11. Its output ports 47 and 48 both lead to node 1, which references `common_123_guard_break.flw`. Port 49 is the non-break exit. This is the only direct reference to flow 123 found among the 393 shared flow members. Native decisions and character-specific flows may exist outside this set.

We inferred the previous-action predicate from its use in the idle and combo graphs. For example, the idle transition labeled as following a blocked hit tests action 2. The first break edge uses the same condition ID and argument with the inverse flag. Both break edges also carry matching timing and partner checks. Their exact runtime meaning has not been measured.

| Edge | Installed conditions | Candidate conditions |
| --- | --- | --- |
| 47 | Both timing checks, partner check, previous action differs from 2, opponent action differs from 46 and 96 | Both timing checks, partner check, previous action differs from 2, opponent action differs from 46 |
| 48 | Both timing checks and partner check | Both timing checks, partner check, previous action differs from 2 |
| 49 | Existing non-break exit | Unchanged |

The second edge already admits opponent action 96 (jump smash) when the shared checks pass. Under a pure, ordered fallback model, the first edge’s extra exclusion cannot change the combined destination. We reuse that space for the new previous-action check. The two condition ranges change from 6 + 3 to 5 + 4, retaining nine disjoint records and their original combined byte length. This can change which edge handles a jump smash, so test that move separately. If edge selection itself has side effects, the model is incomplete.

The [graph check](../jfcp/guard_flow.py) evaluates both parsed graphs across both timing predicates, the partner predicate, prior-flow equality and three opponent classes (46, 96, other). These 48 **modeled combinations** are independent of the count of 48 **attack rows**. No trial outcomes are inferred from the model.

Port 49 also has a condition. Its outlet and single zero-argument predicate match eight other ports in the same reaction graph. No per-edge action is listed for 47, 48 or 49. The meaning and timing of that predicate remain unknown.

The report's `ordered_edge_model` tries the first satisfied edge in port order, evaluating the exit condition both ways for each of 48 inputs. Of the three newly suppressed breaks, each can reach 49 or have no matching edge on that evaluation. The engine might wait, retry or return. [GBC-08](../playtest/index.html#GBC-08) checks responsiveness after the new hit's own reaction ends. One retained jump smash (opponent action 96) changes from 48 to 47 before splitting on the exit condition. [GBC-09](../playtest/index.html#GBC-09) checks the normal jump smash separately. These 96 modeled cases are independent of the 96 lock-state cases. Neither is a failure rate.

## Offline acceptance

1. Start with `GBC-06`. Verify fully charged ground, heavy and jumping smashes against held guard from neutral. Record normal damage and resource changes.
2. Try `GBC-01` with a blocked multi-hit attack followed by a switch. One [community-reported example](https://www.reddit.com/r/jumpforce/comments/hwate5/) uses Kamehameha. Treat it as a reproduction lead. Repeat with an assist, one attacker and overlapping hits.
3. For each route, pair a held-guard trial with an action attempt at matching timing. Check the last locked frame (`GBC-04`) and first actionable frame (`GBC-05`). Separate actual loss of guard, resource changes and visual effects. Mark ambiguous timing unclear.
4. Repeat on the candidate with identical inputs and spacing. Remove it, repeat the baseline, then verify the file snapshot. A successful startup alone is insufficient evidence that the override was read.

Reject the candidate if ordinary breaks stop working, protection persists after recovery, the locked break still occurs or new resource or animation side effects appear. Keep reports free of saves, names, raw game data and install paths.

## Check the recovery boundary with local clips

Open the [frame comparison](../playtest/index.html#GBC-04) on a GBC case. Select A or B for the build being measured. Within that build use two matching constant-rate recordings or enter four frame numbers. The page can step by one nominal video frame. It never captures the screen, uploads clips or includes their paths in a report.

In a control run mark the first block, then the first frame the defender can act. In the attempt mark the same block and the charged impact. Verify that the charge would normally break guard, timing matches and no frames are missing. Enter what happened, then record once. This also increments the normal trial counter.

Δ = (impact − attempt block) − (first free frame − control block). A negative value is protected. Zero is the first actionable frame, where the normal break remains valid. If the first block and charged hit share a video frame or the control is uncertain, record Unclear. A video frame may span more than one game tick. Check uncertain cases in a frame-accurate editor. Do not use this as proof that an uninstalled patch works.

The case counters check each recorded time against the selected setup. GBC-01 to GBC-03 require Δ < 0, GBC-04 requires exactly −1 and GBC-05 requires 0. Use the counters alone for GBC-06 because no hit precedes a neutral charge. Out-of-window clips count as unclear, including old sessions. Their observations remain in the frame table and JSON. Manual counts have no timing check.

For [GBC-07](../playtest/index.html#GBC-07), use both blocked hits in the recovery control. Also measure the first hit alone in a separate run. Count from the first block at frame 0. If the second block occurs at +4, the first hit alone releases at +7 and combined recovery is +10, then impacts at +7 through +9 test the remaining lock. A second block at +7 would leave no demonstrated overlap. Mark an uncertain control unclear.

## Reproducibility

The [profile](../jfcp/combat.py) and [builder](../jfcp/gbc.py) pin the inputs and expected outputs with repak 0.2.3. CI uses synthetic fixtures. For a separate local read-back test against your installed Steam data, run `python -m unittest discover -s tests -p steam_check.py -v`. Both variants are installed and removed only in a disposable directory.

| Local file | Expected SHA-256 |
| --- | --- |
| `JFCP_GBC_2_P.pak` | `c35e8253c7951a458790be36fe12224aff8032829f2ee2199f3a878977dbb277` |
| `JFCP_LoadCheck_2_P.pak` | `9c5bda366569d92c91cab066125c8e06a3b3fc7af9cc4eb6d760c024b832b767` |

Format references include [repak’s entry layout](https://github.com/trumank/repak/blob/v0.2.3/repak/src/entry.rs) and [the Jump Force BNDFLL tooling notes](https://github.com/Olganix/jumpforceTool). Epic’s [general UE4 patch documentation](https://dev.epicgames.com/documentation/unreal-engine/how-to-create-a-patch-platform-agnostic?application_version=4.27) describes higher-priority patch packages. Neither the general documentation nor a package listing establishes support for this particular game build.
