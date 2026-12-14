# Phase 1 · Guard Break Cheese

[English](GBC.md) · [简体中文](GBC.zh-CN.md) · [繁體中文](GBC.zh-TW.md) · [日本語](GBC.ja.md)

[Home](../README.md) · [Playtest plan](ROADMAP.md#gbc-decision-rule)

**Experimental.** You must already own and install the Windows 11 x64 Steam version of JUMP FORCE. The current profile targets Steam app `816020`, build `8523149`. No game files, DLC, character unlockers, keys or prebuilt game packages are provided. Do not share the generated PAK.

> **Steam 3.02 · build `8523149`**. The on-device offline session reached the game and loaded the changes with an existing alternate launcher. Compatibility with a clean stock launcher is unverified. Keep the console open until cleanup finishes. Never put a generated PAK in the game by hand.

[Automated GBC tests](BATTLE.md) check the packaged rules and Lua callbacks. See the separate results for locked Steam startup, lobby readiness and confirmed bouts.

## What the experiment tests

A charged attack should never break guard if an earlier block still prevents action. Once the defender can act, the ordinary guard-break decision should apply immediately.

We found two paths to the same guard-break action. Only one appears to check the defender’s previous action. Our candidate applies that check to both paths. **The previous action is an approximation.** A defender might be free to act before the guard-hit action ends, or an assist or switch might replace the action while a lock is still active. Either observation would disprove this approach.

## Steam 3.02 offline observations · 2026-12-13

A private, reward-free 1v1 on the New York stage used Goku against a guard-only Vegeta. A local script drove the release node directly, skipping the human charge input. For the pressure test it required a blocked first rush hit before the release. A diagnostic let Vegeta fire a counter only after the break reaction completed. A separate run moved the signal to the non-break exit. Neither signal nor the test inputs are part of the candidate.

| Test | Original guard rules | Current experiment |
| --- | --- | --- |
| Standalone ground MAX | Break signal | Break signal |
| Blocked opener immediately into MAX | Break signal | No break signal. The separate exit check fired. |
| Let the opener finish recovering before MAX | No matched reference run | Break signal |
| Real switch, assist, recovery boundary, jumping MAX | Open | Open |

The old graph-only build also blocked the standalone MAX. Moving the break to the first contact alone produced extra knockback. Both attempts failed. For the current version, [the builder](../jfcp/gbc_charge.py) validates 155 MAX motions and changes 142 first-contact records across 68 actor tables. A confirmed block can take the existing recovery branch early, before the move's own second impact. This can affect recovery timing. Test it independently. Direct-hit fields, damage tables and the frame timelines stay byte-identical.

The test establishes a difference in these scripted situations. It does not establish that a player can reproduce the forced sequence, that prior action 2 equals the true lock, or that all 68 actors pass. No live online tests.

The separate `independent_lock_model` assigns both possible lock states to each of the 48 cases. It finds three hypothetical missed protections when an action changes before recovery, and three hypothetical false protections when the action remains after recovery. These six counterexamples describe the proxy's limits. They are not observations, a rate of failure or proof that all states can occur in play.

<a id="practice"></a>
## Switch and support controls · 2026-12-14

[Fixed practice](MENU.md#practice) sets up a player-controlled 3v1. **These matches have passed package checks and still need playtesting.** The first command prepares the pair. The next two launch A and B separately. Quit the game and let cleanup finish between sessions.

```powershell
python -m jfcp offline pair --start gbc-lab
python -m jfcp offline play --start gbc-lab
python -m jfcp offline play --start gbc-lab --guard
```

- [GBC-06](../playtest/index.html#GBC-06) Try a standalone MAX against the guarding CPU. Repeat with the incoming character alone so the release matches the switch trial. Holding guard should still allow a normal break.
- [GBC-01](../playtest/index.html#GBC-01) After the CPU blocks Goku’s Kamehameha, tap switch and charge with the incoming fighter. Mark the last skill block, successful handoff, first MAX contact and outcome. Separate failed switches and late attempts.
- [GBC-02](../playtest/index.html#GBC-02) Keep the lead fighter active and hold for support. Confirm the CPU blocked the teammate before testing the same MAX. Capture who is active and who attacked. Both scenarios need a separate local two-player control with the defender trying to act. Record uncertainty if the pre-contact lock is unknown.

`gbc charge` checks 73 frame binders. Of 155 ground and jumping MAX timelines, 145 have direct pairs (73 ground, 72 air). The 10 without direct pairs include two alternate motions for `chr0080` and one each for `chr0150` and `chr0160`. Two other binders, `chr2120` and `chr2350`, have neither type of MAX motion. All 43 IDs on the initial roster have a pair. This leaves individual variants and actual play unverified.

The `release_coverage.windows` section reports opener start, follow-up start and follow-up end in units of 1/60 second. These are the drill team’s standard ground (300303) and air (305503) assets. Startup, movement, hitstop and collision all affect actual contact. Do not turn the table into a fixed grace period.

| Table ID | Ground 300303 | Air 305503 |
| --- | --- | --- |
| `chr0000` | 16 → 20 → 22 | 7 → 11 → 13 |
| `chr0040` | 10 → 14 → 16 | 10 → 16 → 17 |
| `chr0150` | 8 → 13 → 15 | 8 → 13 → 15 |


## Which attacks need a control case?

The [read-only survey](../jfcp/gbc_coverage.py) compares guard reaction type 5 with the separate `guardStunType` selector. In 73 character tables, 1,444 of 5,944 attack rows pair type 5 with selector 0. Another 5 type-5 rows omit it and 10 other reaction rows use it. In the shared table only 1 of 48 type-5 rows uses selector 0. This is a count of data rows, not unique moves or occurrences in play.

The `attack_coverage` report lists conflicting selectors. The session uses `guardType`, `guardKnockBack` and `guardStunType` from the paired contact. It keeps the shared attack and stun tables intact. A selector alone cannot measure guard lock.

## Check character-specific reactions

The cached first-block index lists 104 plain flow records for 63 actor IDs in this update. It includes `chr1960_002_guard_hit.flw` and `chr1970_002_guard_hit.flw` at record offsets 1,781,076,345 and 1,783,167,353. The names alone do not establish whether those actors are playable or use these flows instead of the shared one. Ten of the 73 attack-table IDs have no flow in this index.

`python -m jfcp gbc actors` verified the source archive and parsed all 387 indexed members. The two local guard graphs are identical to each other and differ from the shared graph. The experiment edits all three reactions and checks the ground and air release variants, including the overrides in `chr1070`, `chr1960` and `chr1970`. Runtime selection for each actor remains unverified. The actor report is `.local/reports/gbc-actors.json`.

## Reproduce locally

Install the [development tools](DEVELOPMENT.md) and close the game. Back up saves separately. `snapshot` is a list of hashes, not a save backup. If you already have an initial snapshot, run `verify` instead of creating it again.

```powershell
python -m jfcp doctor
python -m jfcp snapshot
python -m jfcp gbc inspect
python -m jfcp gbc actors
python -m jfcp gbc charge
python -m jfcp offline build --start offline --guard
python -m jfcp offline play --start offline --guard
python -m jfcp offline status
python -m jfcp verify
```

`gbc inspect` describes the shared reaction. `gbc charge` verifies the current experiment without installing anything. See `.local/reports/gbc-charge.json`. The five IDs with no confirmed pair are `chr0480`, `chr1180`, `chr2120`, `chr2350` and `chr2400`. Their attack tables stay unchanged. They may still use a shared flow. `offline build` checks the entire source PAK, packs and reads back all entries. `offline play` launches via Steam, backs up the last on-disk save before launch and removes its own files on exit.

Close the game first. If the console was interrupted, use **Restore session** or `python -m jfcp offline restore`. The tool refuses to remove unrecognized, replaced or extra files. Keep `.local/offline-session.json` and check the warning. A second process cannot remove a live session. `menu remove` and `gbc remove` apply only to older receipts. `menu build` produces a historical research package. Do not install it manually.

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

Use the `_1_P` update. The 48 shared type-5 rows stay intact. The guard reaction changes 26 bytes in each of three flow files. The current session also includes the paired openers and release logic described above.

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

## Input response after a protected block

Use [GBC-08](../playtest/index.html#GBC-08) in a local two-player match. First confirm that a charged hit was blocked during an existing lock. Stop attacking after contact. Compare two clips from the same build at the same constant frame rate. Match the defender’s input timing and test stepping, guarding again and attacking separately. A guard-only CPU cannot supply this control.

In both clips mark the block, the first frame after hitstop and the first visible response. For zero hitstop repeat the block frame. If the trial never responds, mark the last frame observed and select **No response**. A control of 30 → 33 → 43 took 10 frames after hitstop. A response at 140 → 148 → 162 took 14, so Δ is +4 frames. If the clip instead ended at 162 without a response, only Δ > 4 is known. Shorter observation windows than the control and unconfirmed setups count as unclear. JSON and Markdown retain the raw observations.

The `ground_control_tables` in `gbc charge` list 16 tables including Goku, Piccolo and Gaara. Non-MAX ground motions 300300 to 300302 use ordinary reaction 2 and match the first contact span and local collision fields of 300303. Knockback, hitstop and real contact positions may differ. In all three graphs, `recovery_controls` shows that ordinary node 7 and break-check node 11 share motion 100500 with two different animation arguments. Node 7 has two direct transitions to step action 14. Node 11 has two routes to 123 and one conditional exit. The arguments `(40, 0)` do not establish actual input timing. This audit leaves recovery behavior unchanged.


## Reproducibility

The table below identifies the **legacy graph-only and pose fixtures**. The current 72-entry combat manifest is pinned separately in [gbc_charge.py](../jfcp/gbc_charge.py). The archive hash varies by route, language and options. Run `python -m unittest discover -s tests -p steam_check.py -v` to validate a disposable installation.

| Local file | Expected SHA-256 |
| --- | --- |
| `JFCP_GBC_2_P.pak` | `c35e8253c7951a458790be36fe12224aff8032829f2ee2199f3a878977dbb277` |
| `JFCP_LoadCheck_2_P.pak` | `9c5bda366569d92c91cab066125c8e06a3b3fc7af9cc4eb6d760c024b832b767` |

Format references include [repak’s entry layout](https://github.com/trumank/repak/blob/v0.2.3/repak/src/entry.rs) and [the Jump Force BNDFLL tooling notes](https://github.com/Olganix/jumpforceTool). Epic’s [general UE4 patch documentation](https://dev.epicgames.com/documentation/unreal-engine/how-to-create-a-patch-platform-agnostic?application_version=4.27) describes higher-priority patch packages. Neither the general documentation nor a package listing establishes support for this particular game build.
