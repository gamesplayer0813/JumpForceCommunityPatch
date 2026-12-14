# Combat roadmap

[English](ROADMAP.md) · [简体中文](ROADMAP.zh-CN.md) · [繁體中文](ROADMAP.zh-TW.md) · [日本語](ROADMAP.ja.md)

[Home](../README.md) · [Playtest log](../playtest/index.html) · [Technical setup](DEVELOPMENT.md)

**Phase 1** — [Guard Break Cheese](GBC.md). A scripted offline 1v1 on Steam 3.02 distinguished immediate pressure from a standalone or delayed MAX. Controlled markers are useful for debugging. Verify the same behavior with ordinary controls before release.

The [menu overhaul](MENU.md) runs alongside combat work. Keep required story scenes, save handling, ownership checks and every available counter. Verify boot and return paths, then validate same-session CAC switching and independent movesets and looks against the original inventory. A local profile change alone does not pass this test.

| Order | Work | Exit condition |
| --- | --- | --- |
| 0 | Local development environment | The Steam layout, package checks, file comparison, synthetic V4 archive and a media round trip work. This stage is ready for testing. |
| 1 | Combat data and prototype | Located the flows, verified 72 combat entries and observed the rules in a controlled fight. Cross-check switches and assists next. |
| 2 | Validate the GBC fix | Pass the locked and free-action controls below. Replace the previous-flow approximation if it fails a boundary case. |
| 3 | Asta’s Black Meteorite | Reproduce the whiff, then address the confirmed cause. Pass spacing, height, range and evasion controls. |
| 4 | Other reproducible issues | Triage open reports, fix confirmed bugs individually, repeat earlier checks and publish known limitations. |
| 5 | Release checks | Retest combined changes and rollback. Publish only project-authored tools, instructions and patch rules. |
| 6 | New characters | Begin only after the existing confirmed combat issues are resolved, fixes are stable and the project lead signs off. |

## First playtest

Use [fixed practice](MENU.md#practice) to prepare matched A/B setups. `python -m jfcp offline pair --start gbc-lab` creates a blank GBC log. Use `asta-lab` for tracking. Neither adds observations. Use a second player to test the recovery boundary and a moving target to validate legitimate dodges.

Use offline training or local versus with repeatable inputs. Keep the same game build, team order, stage, facing, frame rate and starting resources for a comparison. Record which other mods are present. A snapshot of an existing installation may contain changes.

1. Open the [log](../playtest/index.html) locally. Enter the starting environment as **A**. Record one setup per JSON session. Leave **B** empty while gathering evidence.
2. **GBC** — start with `GBC-06`. Find a charged attack that breaks held guard from neutral. Then try `GBC-01` with a blocked multi-hit ability and a character switch. Keep the final charged attack and distance the same.
3. **Asta** — find a reliable flat-ground hit at `AST-07`. Move to `AST-01` at point-blank range, `AST-03` at a wall, and `AST-05` with the opponent above Asta. Change just one variable per comparison.
4. Capture the exact input sequence, the cue used for timing, position landmarks and clip timestamps. For GBC, repeat the sequence with an attempted defensive action to establish when action was possible. For Asta, record the target’s vulnerability and the first visible deviation.
5. Try five repetitions to screen each setup. For a repeatable issue, aim for ten valid trials per side and build. Record unclear attempts separately. A single credible counterexample still warrants investigation. These are initial test targets, not claims of statistical certainty.
6. Save JSON to keep the detailed log. After a candidate exists, import the reference session, fill **B** and repeat. Export Markdown for review. A case with a recorded trial counts as coverage only.

## GBC decision rule

Evaluate the defender immediately **before** the incoming guard-break decision. If a prior blocked attack still prevents action, suppress the guard break. Once the defender can act, preserve the original decision. Holding the guard button by itself must never confer protection. Do not count stun applied by the incoming attack itself.

| Case | Condition at impact | Required behavior |
| --- | --- | --- |
| `GBC-01` to `03` | A prior block still locks the defender during a switch, an assist or a same-character follow-up | Guard holds for every confirmed locked impact. |
| `GBC-04` | Last confirmed locked frame | Guard holds. |
| `GBC-05` | First actionable frame, guard still held | A normally eligible charged break succeeds immediately. |
| `GBC-06` | Neutral, holding guard, valid charged contact | Normal break succeeds. |
| `GBC-07` | One source expired, another block still locks the defender | Guard holds until the remaining lock ends. |
| [`GBC-08`](../playtest/index.html#GBC-08) | Stop attacking after a protected impact | After hit stop and any new guard stun, record the first action or observation period without a response. |
| [`GBC-09`](../playtest/index.html#GBC-09) | Charged jumping smash from neutral | Preserve a verified break at the same jump height and distance. Compare recovery and resources. |

**How to establish the boundary.** Pair the held-guard trial with a timing-matched trial that attempts an otherwise legal action. Record the last blocked hit, the break contact and the first observable defensive response. Count recorded video frames as video frames. Input buffering, hit stop, camera effects and capture rate can obscure the actual simulation frame. If the distinction cannot be made, mark the trial unclear. A break animation without an actual loss of guard is insufficient evidence.

**Implementation investigation.** The [candidate](GBC.md) uses the prior guard-hit flow as an approximation. Compare the locked state across incoming, outgoing and assisting characters. Test whether protection ends incorrectly on a switch or on the first of several overlapping effects. Reject any fixed grace period that interferes with the first actionable frame.

**Acceptance.** No confirmed locked break may survive. A normal charged break must remain possible on the first actionable frame and from neutral. Check ordinary blocked strings, unguarded damage, throws, stamina, chip damage and combo recovery separately for unrelated changes.

## Asta investigation

`python -m jfcp asta inspect` writes `.local/reports/asta-inspect.json`. Skill 42003 maps to actor 420, name 158 and awakening flow 341. The name matches all four installed language tables. The avatar catalog lists it too. The optional `--tracking` experiment clears one bit of `isPassedTargetHomingCat` in the shared action parameter table. This may also affect avatars using this skill. Keep it off for GBC testing.

Fourteen fourth-slot moves share both TURN records. Only 341 has the pass-target cutoff among those peers. Its approach asset runs for 17/60 s with no contact record. The loop begins with attack 1420400. The comparison flow 345 has a contact record at 10/60 s in its approach. These are asset times. The loop timer argument 47 is not a measured frame count. Do not expand hitboxes or assume the missing approach event is a defect.

Against stationary Vegeta inside the 2 m test threshold, the original and the one-bit candidate both displayed **104 Hits** and a skill seal. Both also connected in a scripted jump-timing test. Target height at contact was not measured. **No tracking improvement established.** Next compare a moving opponent, corners, slope and recovery timing against the mid-range control.

| Case | Change one variable | Watch for |
| --- | --- | --- |
| `AST-01` and `02` | Centered contact and slight lateral offsets, mirrored | Late turning, passing through the target, camera-only misalignment |
| `AST-03` and `04` | Square and glancing wall approaches, matched to open ground | Early stopping, sliding, contact without the hit sequence |
| `AST-05` and `06` | Target slightly above or below Asta | Height limit, recovery, loss of vulnerability or landing timing |
| `AST-07` | Known reliable mid-range hit | Stable contact, damage and sequence timing |
| `AST-08` and `09` | Known out-of-range miss and successful dodge | Normal range and counterplay still work |

Separate an incorrect heading from an early stop, an inactive hit check and a missing cinematic trigger. Compare the approach, contact and damage frames. Rule out recovery or invulnerability before counting a miss as a tracking bug. If a setup cannot legally occur, leave it untested and explain why.

Fix only the confirmed failing step. Prefer a move-specific change. A candidate should resolve reproducible in-range whiffs while preserving the flat-ground control, out-of-range misses, successful evasions, damage, startup, recovery and resource cost. Do not change a shared movement or targeting rule without retesting other moves that use it.

## Release and expansion

Each fix needs a build ID, steps to reproduce, reference and candidate observations, a small reviewable change, an installation test, a rollback test and any known conflicts. Retest both suites together before packaging. A local archive is never proof that a fix loaded. Players must own and install the Windows 11 x64 Steam version. Never publish game files, locally generated game archives, DLC or unlockers.

Report other issues with the [combat form](https://github.com/gamesplayer0813/JumpForceCommunityPatch/issues/new?template=combat.yml). Prioritize crashes and loss of control, then wrong move behavior, then visual problems. Track balance requests separately from defects. Retire a case only after someone else can repeat the result.

When the existing confirmed issues are resolved, prototype **one** original or authorized character in a separate experiment. First check whether an additional slot is feasible without displacing the existing roster or changing saves. Test selection, movement, assists, switching, awakening, UI and rollback before committing to a full roster expansion.
