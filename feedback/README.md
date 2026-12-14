# JUMP FORCE · Community feedback

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

[Project](../README.md) · [Offline review board](index.html) · [Test log](../playtest/index.html) · [Methods and evidence limits](EVIDENCE.md)

**194 items · 2026-12-13 · Windows 11 x64 · Steam build 8523149**

Distinct reports and requests, sorted by proposed review priority. Nothing here commits the team to a fix. GBC and Asta remain the first gameplay investigations.

Download the repository and open `feedback/index.html` locally. Filter the list, set a priority and order, then record the test result separately from your decision. Export JSON for backup. No sign-in, installation or game changes. The JSON is private.

Read 22,490 unique Steam review records from 2019-02-14 to 2026-12-12. The API summary listed 22,492. Keyword screening across 29 language tags was followed by targeted reading of reviews, Steam discussions, Reddit, press and patch notes. Coverage is incomplete. Subsequent offline checks of the hub and startup are marked separately.

Recent means a relevant player report from 2023 onward, not a verified Windows 11 bug. Old reports still need testing. A patch can change a move without fixing every complaint. Label evidence does not prove a working menu. P4 is parked even if the underlying impact was severe.

## Jump to a priority

| Priority | Items |
| --- | ---: |
| [P0 · First checks](#p0) | 13 |
| [P1 · High](#p1) | 37 |
| [P2 · Medium](#p2) | 82 |
| [P3 · Low](#p3) | 34 |
| [P4 · Parked](#p4) | 28 |

<a id="p0"></a>

## P0 · First checks

| ID | Reported issue | Area | Evidence status | Suggested fit | Assessment and next check | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| G01 | Switch after a blocked super breaks a locked guard | Combat | Local data only | Combat review | A scripted 1v1 blocked the immediate follow-up and allowed a delayed MAX. GBC-01/04/05 still need a real switch and adjacent recovery frames. Check 08/09 too. | [Reddit 2023-01-23][src-GBC] · [Reddit 2020-11-01][src-switch] · [JFCP 2026-12-13][src-jf] · [JFCP 2026-12-13][src-local] |
| A01 | Black Meteorite overshoots at point-blank range | Combat | Local data only | Combat review | The stationary close test hit in both builds. Compare AST-01/02 with AST-07 on both sides and log first contact. Flow 341 starts its hit window in the loop. | [Reddit 2021-09-26][src-astaclose] · [Reddit 2020-07-01][src-astatrack] · [JFCP 2026-12-13][src-plan] · [JFCP 2026-12-13][src-local] |
| S01 | Progress or avatar missing after reinstall or offline play | Saves & ownership | Older, unconfirmed | Diagnose first | Back up first. Compare copies, account and cloud state without overwriting saves. | [Steam Discussions 2019-06-05][src-savepc] · [Steam Discussions 2022-01-08][src-lost] · [Steam 2019-02-19][src-r20747] |
| S02 | Corrupt-save prompt repeats at startup | Saves & ownership | Older, unconfirmed | Diagnose first | On copies only, isolate restart and sync conflicts and capture the exact prompt. | [Steam Discussions 2019-02-15][src-corrupt] · [Steam 2019-02-17][src-r21130] · [JFCP 2026-12-13][src-local] |
| S03 | New progress fails to save | Saves & ownership | Reported since 2023 | Diagnose first | A brief 2024 report. Reopen a disposable save after one match and compare progress. | [Steam 2024-01-20][src-r834] |
| P01 | Launch exits before the title screen | PC stability & display | Reported since 2023 | Diagnose first | Baseline reached the title before and after removal. The unsigned test PAK failed on its missing signature, a separate cause from unmodified startup reports. | [Steam Discussions 2026-09-05][src-t11] · [Steam Discussions 2025-03-25][src-t64] · [Steam Discussions 2025-11-04][src-t44] · [JFCP 2026-12-13][src-local] |
| P02 | Startup reports a missing or uninitialized anti-cheat component | PC stability & display | Reported since 2023 | Outside scope | Reports continued through 2025. Record the environment and refer to official support. | [Steam Discussions 2025-08-22][src-t13] · [Steam Discussions 2024-11-29][src-t91] · [Steam Discussions 2025-04-12][src-t75] |
| P03 | Startup rejects a PAK version | PC stability & display | Reported since 2023 | Diagnose first | Check the actual error. The JFCP trial reported a missing signature. That does not reproduce a mismatched package version. | [Steam Discussions 2023-06-06][src-t175] · [JFCP 2026-12-13][src-local] |
| P04 | UE4 crash at the tutorial finisher or prologue exit | PC stability & display | Older, unconfirmed | Diagnose first | Use a disposable profile. Separate the last attack from the following scene load. | [Steam 2022-02-02][src-r3983] · [Steam Discussions 2019-02-26][src-prologue] |
| P05 | Crash when a fight or training session ends | PC stability & display | Older, unconfirmed | Diagnose first | Separate results, save and hub return. Start offline and check whether the result persists. | [Steam Discussions 2022-07-14][src-afterfight] · [Steam 2021-06-17][src-r9737] |
| P06 | Startup hangs at 1% or on the start screen | PC stability & display | Older, unconfirmed | Diagnose first | Time cold and warm starts separately at each hang point. A new reply alone proves little. | [Steam Discussions 2019-12-23][src-t141] · [Steam 2022-02-01][src-r4047] |
| P07 | Black screen on launch, sometimes with a cursor | PC stability & display | Older, unconfirmed | Diagnose first | Group by monitor, window mode and audio. Check whether intro video playback is involved. | [Steam 2019-05-02][src-r19415] · [Steam 2019-02-19][src-r20744] |
| S04 | Previously purchased DLC is no longer detected | Saves & ownership | Reported since 2023 | Diagnose first | Check ownership, installation and story gates. Diagnose only, never grant access. | [Steam 2025-11-30][src-r162] · [Steam Discussions 2020-12-24][src-dlcmissing] · [Bandai Namco 2021-11-16][src-shutdown] · [JFCP 2026-12-13][src-local] |

<a id="p1"></a>

## P1 · High

| ID | Reported issue | Area | Evidence status | Suggested fit | Assessment and next check | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| G02 | Assist pressure may allow a guard break without switching | Combat | Conflicting evidence | Combat review | GBC-02/07. Test active assist, lingering hits and overlap. Check actual loss of guard. | [Reddit 2020-07-12][src-battle] · [Reddit 2019-09-17][src-assist] · [JFCP 2026-12-13][src-jf] |
| G03 | Toguro light into charged down tilt may deny action | Combat | Conflicting evidence | Combat review | GBC-03. Separate hit from block. Compare mobility, escape and sidestep availability. | [Reddit 2022-01-06][src-chain] · [Steam Discussions 2021][src-toguro] · [Reddit 2023-01-23][src-GBC] |
| G04 | Piccolo pressure or a delayed hit into guard break | Combat | Older, unconfirmed | Combat review | Repeat solo and assist routes separately. Exclude prior hit stun from the guard fix. | [Reddit 2019-09-16][src-solo] · [Reddit 2019-09-17][src-assist] |
| G05 | Guard-break slow motion plays while guard holds | Combat | Conflicting evidence | Combat review | Trace stamina, lock, follow-up light and health. Separate presentation from actual breaks. | [Reddit 2019-08-14][src-illus] · [Reddit 2019-09-17][src-assist] |
| G06 | Turtling may be too strong against normal charged breaks | Combat | Preference or design | Combat review | Regression control for GBC-05/06. Preserve first-free breaks without nerfing normal guard. | [Steam 2026-06-03][src-r59] · [Steam 2022-01-31][src-r4110] · [JFCP 2026-12-13][src-local] |
| A02 | Asta’s combo into ultimate varies by stage | Combat | Older, unconfirmed | Combat review | AST-03 to 06. Vary wall distance, elevation and facing separately. Terrain remains a hypothesis. | [Reddit 2021-09-27][src-astamap] · [Reddit 2021-09-26][src-astaclose] · [JFCP 2026-12-13][src-plan] |
| A03 | Asta’s Demon-Dweller Sword follow-ups may drop | Combat | Conflicting evidence | Combat review | Test the skill alone first, then add assist and ultimate to locate the first missed contact. | [Reddit 2021-09-27][src-astamap] · [JFCP 2026-12-13][src-plan] |
| P08 | Cannot exit the mission area | PC stability & display | Reported since 2023 | Diagnose first | Capture mission, story step and menu access. Seek a minimal reproduction of this isolated report. | [Steam 2024-01-11][src-r843] |
| P09 | Recurring UE4 crashes during missions | PC stability & display | Older, unconfirmed | Diagnose first | Group by mission, move, map and crash phase. Newer general reports lack a trigger. | [Steam 2022-01-05][src-r4772] · [Steam 2022-01-04][src-r4822] · [Steam 2023-05-11][src-r1271] |
| P10 | Time-stop ultimates reportedly end online matches | PC stability & display | Older, unconfirmed | Diagnose first | One old report. Compare Jotaro and DIO offline without mods. Separate crashes from disconnects. | [Steam 2021-11-26][src-r6914] |
| P11 | Offline fights periodically run in slow motion | PC stability & display | Older, unconfirmed | Diagnose first | Compare elapsed time, frame times and the fight clock to separate stutter from simulation slowdown. | [Steam 2021-06-25][src-r9335] · [Steam Discussions 2019-02-14][src-slow] · [Steam 2022-01-01][src-r5007] |
| P12 | Hub frame drops differ from match performance | PC stability & display | Reported since 2023 | Diagnose first | Compare a fixed hub route with training at the same resolution. Log frame-time spikes. | [Steam 2023-09-15][src-r1018] · [Steam Discussions 2019-03-14][src-hitch] |
| I01 | Controller stops working or is never recognized | Input | Reported since 2023 | Diagnose first | Test Xbox and PlayStation pads, connection before boot and Steam Input modes separately. | [Steam Discussions 2023-07-16][src-t173] · [Steam 2023-06-11][src-r1219] · [Steam Discussions 2019-02-12][src-t107] |
| I02 | Both local controllers bind to player one | Input | Conflicting evidence | Diagnose first | Compare identical and mixed pads and keyboard assignment. Some combinations work. | [Steam Discussions 2019-02-16][src-t131] · [Steam Discussions 2019-02-16][src-controllers] · [Steam reply 2024-04-01][src-t131later] |
| I03 | LB and LT both switch instead of allowing dash or escape | Input | Reported since 2023 | Diagnose first | Compare device test, Steam mapping and game response for the 2025 report. | [Steam Discussions 2025-05-12][src-t52] |
| I04 | Controller prompts obscure keyboard controls in the tutorial | Input | Reported since 2023 | Diagnose first | Check confirm, cancel, guard and pause prompts before and after rebinding. | [Steam Discussions 2023-02-12][src-t130] · [Steam Discussions 2023-05-04][src-t129] · [Steam 2022-01-04][src-r4834] · [dsogaming.com 2019][src-dso] |
| I05 | Delayed action or guard after input | Input | Older, unconfirmed | Combat review | Measure input to first visible response offline from neutral, then compare lock and network cases. | [Steam 2022-10-30][src-r1874] · [Steam 2021-02-20][src-r12033] |
| I06 | Inputs appear lost after cinematic abilities | Input | Older, unconfirmed | Combat review | Repeat the same cinematic. Step guard, dodge and counter inputs past normal recovery. | [Steam 2019-11-27][src-r17881] |
| I07 | Assist hold becomes an unintended switch | Input | Older, unconfirmed | Combat review | Log press and release timing in neutral, guard and combo states. | [Steam 2021-08-03][src-r8081] · [JFCP 2026-12-13][src-local] |
| F01 | Some throw-to-ultimate routes seem inescapable | Combat | Conflicting evidence | Combat review | Test Kakashi, Gaara and DIO separately. Distinguish normal escape, awakening, block and empty meter. | [Reddit 2021-06-14][src-kakashi] · [Reddit 2020-06-21][src-dio] · [Reddit 2020-06-04][src-big] · [JFCP 2026-12-13][src-local] |
| F02 | Kenshin’s throw link varies with target size | Combat | Older, unconfirmed | Combat review | Repeat on three body sizes. Compare first recovery frame and contact position. | [Reddit 2020-06-04][src-big] |
| F03 | R3 team-awakening strings may deny escape | Combat | Conflicting evidence | Combat review | Vary awakening meter, hit phase and stage transition. Identify valid counterplay before balancing. | [Reddit 2020-05-17][src-rthree] · [Reddit 2024-08-11][src-r3late] |
| F04 | Escape into a super may defeat a timed chase | Combat | Conflicting evidence | Combat review | Hold matchup and range fixed. Compare immediate and delayed chases and both action windows. | [Reddit 2021-08-13][src-escapeult] · [Reddit 2022-05-18][src-escape] |
| F05 | Switching during a counter exchange may erase the punish | Combat | Older, unconfirmed | Combat review | Compare a switch with no switch at the same counter frame. Track targeting and hit resolution. | [Reddit 2020-10-01][src-switchdodge] |
| F06 | Throw may whiff when chained from a blocked rush | Combat | Older, unconfirmed | Combat review | Compare raw throw with rush into throw. Control pushback, range and throw protection. | [Steam 2022-01-31][src-r4110] |
| F07 | Camera clips walls or follows the wrong fighter after a big hit | Combat | Older, unconfirmed | Combat review | Repeat head-on and oblique near a wall. Separate camera loss from move tracking. | [Steam 2021-08-03][src-r8081] · [Steam 2021-03-12][src-r11790] |
| F08 | Large fighters obscure the opponent’s startup | Combat | Older, unconfirmed | Diagnose first | Compare Blackbeard and Kaguya to an average body on one stage. Check camera height and visibility. | [Steam 2021-03-12][src-r11790] |
| F09 | Opponent awakens after apparent ultimate contact | Combat | Older, unconfirmed | Combat review | Record first contact, health change and cut-in separately. Rule out trades and invulnerability. | [Steam 2021-07-27][src-r8161] |
| F10 | Combo resets may bypass scaling or deny defense | Combat | Conflicting evidence | Combat review | Compare held guard, buffered escape and idle. A real actionable gap is a mix-up, not proof of an infinite. | [Reddit 2021-07-01][src-combo] · [Reddit 2021-07-20][src-giorno] · [Reddit 2022-03-12][src-aizen] |
| F11 | Rapid awakening and switch may lock the opponent out of awakening | Combat | Older, unconfirmed | Combat review | Fix both meters and compare a normal awakening with a quick switch. Duration unknown. | [Reddit 2020-07-12][src-battle] · [Reddit 2020-05-17][src-rthree] |
| F12 | Stage transition may allow a hit before the other fighter can act | Combat | Older, unconfirmed | Combat review | Swap sides and time first movement, guard and contact. Check for a legal pursuit. | [Reddit 2020-07-12][src-battle] |
| F13 | Cell’s aerial attack reportedly slows after a stage transition | Combat | Older, unconfirmed | Combat review | Compare the same move before and after a transition. Separate hit stop from sustained slowdown. | [Reddit 2020-07-12][src-battle] |
| F14 | Amaterasu may cause frame drops and delayed inputs | Combat | Older, unconfirmed | Diagnose first | Measure frame times around the effect on one stage offline before blaming networking. | [Reddit 2020-07-12][src-battle] · [Reddit 2020-11-24][src-ichigo] |
| F15 | Reported hitbox and visible-range mismatch | Combat | Reported since 2023 | Combat review | Compare rushes and beams from one landmark. Map each side per move before changing reach. | [Steam 2023-07-02][src-r1161] · [Steam 2022-08-23][src-r2129] |
| P13 | Lingering process and desktop stalls after exit | PC stability & display | Older, unconfirmed | Diagnose first | One report, no cause established. Observe normal shutdown and resource use in isolation. | [Steam 2022-04-29][src-r2818] |
| P22 | Owner reports offline play unavailable | PC stability & display | Reported since 2023 | Diagnose first | Sparse 2025 report. Isolate launch, login prompt or offline menu. Offline content was retained. | [Steam Discussions 2025-01-06][src-t88] · [Bandai Namco 2021-11-16][src-shutdown] |
| F16 | Point-blank raw throws sometimes pass through the target | Combat | Older, unconfirmed | Combat review | Exclude throw evasion, recovery protection and facing without a prior rush. Compare F06. | [Steam 2019-07-06][src-r18711] · [Steam 2022-01-31][src-r4110] · [JFCP 2026-12-13][src-local] |

<a id="p2"></a>

## P2 · Medium

| ID | Reported issue | Area | Evidence status | Suggested fit | Assessment and next check | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| B01 | Blackbeard’s Dark End can sustain oppressive loops | Balance | Changed, retest | Discuss as option | 2.05 changed duration, radius and interruption. Retest consecutive blocks and interruptions. | [Reddit 2020-12-21][src-dark] · [Bandai Namco 2021-01-28][src-patch205] · [Reddit 2021-01-28][src-nerfday] |
| B02 | Avatar Dark End may differ from Blackbeard’s version | Balance | Conflicting evidence | Discuss as option | The notes name Teach. Compare the avatar version’s radius, cost and knockdown behavior separately. | [Reddit 2021-01-28][src-darkCaC] · [Bandai Namco 2021-01-28][src-patch205] |
| B03 | Cell’s Perfect Barrier was cheap to repeat | Balance | Changed, retest | Discuss as option | 2.05 changed meter cost. Measure current use and recovery before considering another adjustment. | [Reddit 2020-10-01][src-switchdodge] · [Bandai Namco 2021-01-28][src-patch205] · [Reddit 2021-01-28][src-nerfday] |
| B04 | Red Hawk block duration and vertical reach feel excessive | Balance | Changed, retest | Combat review | 2.05 reduced block stun. Test vertical reach and assist behavior independently. | [Reddit 2020-07-12][src-battle] · [Bandai Namco 2021-01-28][src-patch205] · [Reddit 2021-08][src-annoy] |
| B05 | Ichigo’s ranged tracking and repeated assist pressure | Balance | Changed, retest | Discuss as option | An early patch changed tracking and assist hits. Later complaints warrant separate tests. | [Reddit 2020-11-24][src-ichigo] · [Bandai Namco 2019-02-27][src-patch102] · [Reddit 2020-05-01][src-spam] |
| B06 | Ryo’s ranged fire and rocket tracking dominate neutral | Balance | Changed, retest | Discuss as option | Rocket tracking was adjusted. Retest revolver pressure separately from the rockets. | [Reddit 2020-05-01][src-spam] · [Bandai Namco 2019-02-27][src-patch102] · [Reddit 2020-07-12][src-battle] |
| B07 | Kurapika’s throw into Steal Chain still reported to drop | Balance | Conflicting evidence | Combat review | 2.05 explicitly added the link. Test the reported exception across sizes, ranges and timings. | [Reddit 2021-01-28][src-patchreact] · [Bandai Namco 2021-01-28][src-patch205] |
| B08 | Aizen’s barrier into Black Coffin reset feels oppressive | Balance | Preference or design | Discuss as option | Check barrier duration, lock, sidestep and punish gaps. Establish whether it is a true combo. | [Reddit 2022-03-12][src-aizen] · [Reddit 2020-11-24][src-ichigo] |
| B09 | Giorno resets, healing and team lockout feel too rewarding | Balance | Preference or design | Discuss as option | Owners only. Measure healing and lockout duration separately. No entitlement changes. | [Reddit 2021-07-20][src-giorno] · [Reddit 2021-08][src-annoy] |
| B10 | Meruem’s pressure and assist synergy feel excessive | Balance | Preference or design | Discuss as option | Owners can swap assists at equal resources. Compare damage and escape opportunities. | [Reddit 2022-03-12][src-aizen] · [Reddit 2021-07-20][src-giorno] · [Reddit 2021-08][src-annoy] |
| B11 | Mobility recovery after Bakugo’s drain feels too slow | Balance | Older, unconfirmed | Discuss as option | Owners can compare first usable mobility after normal depletion and this move. | [Reddit 2020-07-12][src-battle] |
| B12 | Todoroki’s burst damage and fast skills feel overtuned | Balance | Preference or design | Discuss as option | Match levels, team stats and cost, then compare similar moves. Avoid a global damage change. | [Reddit 2020-07-12][src-battle] · [Steam 2025-06-19][src-r257] |
| B13 | Gaara’s hold can run down the round clock | Balance | Preference or design | Discuss as option | Compare the match clock on immediate release versus a full hold and check escape options. | [Reddit 2020-07-12][src-battle] · [Reddit 2020-10-01][src-switchdodge] |
| B14 | Killua’s rush paired with assists limits defensive choices | Balance | Preference or design | Discuss as option | Test step, guard and assist interruption at fixed range. Distinguish pressure from guaranteed hits. | [Reddit 2024-08-11][src-r3late] · [Reddit 2020-11-24][src-ichigo] |
| B15 | Gon and Kurapika feel slow to recover on whiff | Balance | Preference or design | Discuss as option | Time whiff to first guard with matched inputs and reach. Avoid blanket speed changes. | [Reddit 2020-09-24][src-weak] · [Reddit 2020-04-14][src-recovery] |
| B16 | Super armor can erase punish opportunities | Balance | Preference or design | Discuss as option | Compare throws, ranged hits and post-block punish windows per move before changing armor. | [Reddit 2019-10-12][src-fightfix] · [Reddit 2020][src-rework] |
| B17 | Safe special-move loops crowd out other play | Balance | Preference or design | Discuss as option | Track resource cycles and interrupt windows. Review only reproducible loops. | [Reddit 2020-05-01][src-spam] · [Reddit 2020-11-24][src-ichigo] · [Steam 2021-12-08][src-r5866] |
| P14 | Game launches on the wrong monitor | PC stability & display | Reported since 2023 | Diagnose first | Record primary display, scaling and fullscreen mode. Check persistence after restart. | [Steam 2025-11-21][src-r167] · [Steam 2021-12-11][src-r5805] |
| P15 | Motion blur feels excessive with no obvious off switch | PC stability & display | Conflicting evidence | Discuss as option | Early review tied blur to post-processing. A current label exists. Test actual control independence. | [Steam 2024-07-16][src-r581] · [primagames.com 2019][src-prima] · [JFCP 2026-12-13][src-local] |
| P16 | Ultrawide modes are missing or blurry | PC stability & display | Older, unconfirmed | Discuss as option | Compare viewport, HUD and cutscene cropping at both ratios. Preserve fair visibility. | [Steam Discussions 2019-02-12][src-uw] · [Steam 2022-01-30][src-r4151] · [Steam 2021-05-23][src-r10033] |
| P17 | Resolution increases can slow combat and frame rate | PC stability & display | Older, unconfirmed | Diagnose first | Separate CPU and GPU limits, then change resolution alone and time the fight. | [Steam Discussions 2019-02-19][src-resolution] · [Steam Discussions 2019-02-14][src-slow] |
| P18 | 60 FPS ceiling on high-refresh displays | PC stability & display | Preference or design | Discuss as option | Check frame dependencies in input and animation before touching simulation timing. | [Steam 2021-05-23][src-r10033] · [Steam Discussions 2019-02-15][src-t170] · [primagames.com 2019][src-prima] · [JFCP 2026-12-13][src-local] |
| P19 | Frequent or long loads at boot, selection and results | PC stability & display | Changed, retest | Diagnose first | 1.01 improved loads but later complaints remain. Time each transition and count loads. | [Steam Discussions 2022-10-31][src-t218] · [Steam 2023-06-19][src-r1202] · [Steam 2026-01-19][src-r135] · [Steam News 2019-02-21][src-n16] |
| P20 | Brief pauses on hit | PC stability & display | Older, unconfirmed | Diagnose first | Compare hit, guard and whiff against expected hit stop before changing feedback. | [Steam 2021-11-26][src-r6893] |
| I08 | PlayStation users see Xbox button glyphs | Input | Conflicting evidence | Diagnose first | Still reported in 2026. PC tests and current labels suggest checking manual glyph selection first. | [Steam 2026-01-24][src-r133] · [primagames.com 2019][src-prima] · [JFCP 2026-12-13][src-local] |
| I09 | Bindings and graphics are hidden behind the introduction | Input | Conflicting evidence | Diagnose first | Menus do exist in reports. Document when they open and how to reach them on keyboard. | [Steam Discussions 2023-02-12][src-t130] · [Steam reply 2024-04-02][src-t130later] · [Steam Discussions 2019][src-sysmenu] · [JFCP 2026-12-13][src-local] |
| I10 | Unintuitive keyboard defaults for pause and confirm | Input | Preference or design | Discuss as option | Verify defaults on a blank profile. Consider optional presets that preserve bindings. | [Steam 2023-06-24][src-r1184] · [Steam 2021-11-28][src-r6530] · [Steam Discussions 2019-02-18][src-keyboard] |
| I11 | Mouse navigation and camera controls feel absent | Input | Conflicting evidence | Discuss as option | PC review reports menu input and right-button camera movement. Retest by screen. | [Steam 2021-12-27][src-r5359] · [Steam 2022-01-04][src-r4804] · [dsogaming.com 2019][src-dso] |
| I12 | Changing input devices mid-session is unreliable | Input | Older, unconfirmed | Diagnose first | Compare boot order, hot-plugging and focus changes. Watch whether prompts follow the device. | [Steam 2021-11-27][src-r6727] · [Steam Discussions 2022-09-19][src-t213] |
| I14 | Charge-release threshold is hard to read | Input | Older, unconfirmed | Diagnose first | Compare hold time, visual cue and attack tier. Check feedback before changing timing. | [Steam 2021-08-03][src-r8081] |
| S05 | No clear safe way to restart the campaign | Saves & ownership | Reported since 2023 | Discuss as option | Check whether a new avatar creates a new campaign. Do not use save deletion as the default. | [Steam Discussions 2025-07-28][src-t62] · [Steam 2024-03-07][src-r775] · [Steam 2023-02-17][src-r1477] |
| S06 | New avatars inherit the original story team | Saves & ownership | Conflicting evidence | Diagnose first | Separate event allegiance and story faction. Older lobby advice may no longer apply. | [Steam Discussions 2019-02-12][src-teams] · [Steam 2023-02-17][src-r1477] · [Reddit 2020-11-13][src-switchTeam] · [JFCP 2026-12-13][src-local] |
| S07 | Final all-achievements award may not trigger | Saves & ownership | Conflicting evidence | Diagnose first | The reporter later succeeded. Check offline completion and subsequent results. No achievement edits. | [Steam Discussions 2025-05-28][src-t70] · [Steam reply 2025-05-29][src-t70later] |
| B18 | Rush and heavy strings feel too similar across the roster | Balance | Preference or design | Discuss as option | Compare cancel points and branches across styles. Keep systemic redesign optional. | [Steam 2026-12-01][src-r5] · [Steam 2026-06-03][src-r59] · [Steam 2022-01-16][src-r4453] |
| B19 | High-speed counters feel mashable yet hard to time reliably | Balance | Conflicting evidence | Discuss as option | Compare single taps, repeated taps and buffering. Check teaching cues first. | [Steam 2021-05-29][src-r9946] · [Reddit 2024-08-11][src-r3late] · [Reddit 2021-04-16][src-counter] |
| B20 | Counter exchanges drag on and may overreward meter | Balance | Preference or design | Discuss as option | Record mobility and ability gauges separately before and after each exchange. | [Steam 2021-05-29][src-r9946] · [Steam 2022-01-31][src-r4110] · [JFCP 2026-12-13][src-local] |
| B21 | A sliver can allow escape while a single use drains mobility | Balance | Conflicting evidence | Discuss as option | Test eligibility and actual cost at different starting values as separate rules. | [Reddit 2020-09-01][src-stamina] · [Reddit 2019-10-12][src-fightfix] · [JFCP 2026-12-13][src-local] |
| B22 | Combo protection cuts off assist extensions too early | Balance | Preference or design | Discuss as option | Compare knockdown and invulnerability onset. Preserve anti-infinite protection. | [Steam 2023-01-26][src-r1554] · [Steam 2022-01-31][src-r4110] |
| B23 | Directional rushes have inconsistent cancel options | Balance | Preference or design | Discuss as option | Map cancelability by character and hit number before blaming missed inputs. | [Steam 2022-01-31][src-r4110] · [Steam 2021-02-20][src-r12033] |
| B24 | Ultimate startup and clash priority feel uneven | Balance | Preference or design | Discuss as option | Compare early, late and simultaneous activations. Separate presentation from active frames. | [Steam 2021-07-27][src-r8161] · [Steam 2026-06-03][src-r59] · [Steam 2025-06-19][src-r257] |
| B25 | DLC fighters are perceived as stronger than the base roster | Balance | Preference or design | Discuss as option | Use matched tests by owners only. Perceived strength is not a measured win rate. | [Steam 2026-05-06][src-r75] · [Steam 2023-02-08][src-r1508] |
| B26 | Avatar ability mixing may create overtuned builds | Balance | Preference or design | Discuss as option | Record legally available combinations and cost. Control level and equipment. | [Reddit 2021-03-15][src-custommoves] · [Reddit 2020-08-18][src-caccos] · [Reddit 2020-10-26][src-cac] |
| B27 | Shared team health and lineup-dependent durability divide players | Balance | Preference or design | Discuss as option | Swap one teammate at equal levels and record total health. Separate bars are a ruleset request. | [Steam 2021-11-30][src-r6274] · [Steam 2025-10-14][src-r192] · [Steam 2019-02-19][src-r20751] · [JFCP 2026-12-13][src-local] |
| B28 | Short rounds may reward running out the clock | Balance | Preference or design | Discuss as option | Check whether cinematics, holds and transitions pause the clock. Consider optional timers. | [Reddit 2020-07-12][src-battle] · [Steam 2020-06-21][src-r15629] |
| B29 | Support may become available again immediately after awakening | Balance | Preference or design | Discuss as option | Compare support cooldown after normal and team awakening. Check for an intended reset. | [Reddit 2020-07-12][src-battle] · [Reddit 2024-08-11][src-r3late] |
| Q01 | Training dummy lacks programmable responses and playback | Training & replays | Preference or design | Diagnose first | Inventory block, escape, step and delayed-response options to support GBC testing. | [Reddit 2021-06-12][src-trainer] · [Steam 2022-08-23][src-r2129] |
| Q02 | No convenient untimed two-player practice | Training & replays | Preference or design | Discuss as option | Evaluate local practice first. Network sessions are outside the test plan. | [Reddit 2021-06-12][src-trainer] |
| Q03 | Tutorials inadequately explain counters and escapes | Training & replays | Older, unconfirmed | Diagnose first | Start with a repeatable drill, then check which input cues are missing. | [Steam 2022-08-23][src-r2129] · [Steam 2022-01-02][src-r4925] · [JFCP 2026-12-13][src-local] |
| Q04 | Training combos may drop in live multiplayer | Training & replays | Older, unconfirmed | Diagnose first | Control dummy recovery and guard. Compare existing footage only. Never test the patch online. | [Steam 2021-05-23][src-r10025] · [Steam 2019-03-28][src-r19715] |
| Q05 | Old match replays may break after updates | Training & replays | Local data only | Diagnose first | The build has a version warning. Check copies. This does not imply every update breaks playback. | [Steam 2019-03-28][src-r19715] · [JFCP 2026-12-13][src-local] |
| M01 | Mission damage feels one-sided even at similar levels | Missions & CPU | Reported since 2023 | Discuss as option | Hold level, difficulty, gear and team fixed. Check mission multipliers first. | [Steam 2026-01-19][src-r135] · [Steam 2025-09-09][src-r210] · [Steam 2023-08-03][src-r1095] · [Steam 2024-09-04][src-r526] |
| M02 | CPU seems to read inputs and react instantly | Missions & CPU | Reported since 2023 | Diagnose first | Randomize action and delay. Measure response timing before inferring input reading. | [Steam 2023-08-14][src-r1073] · [Steam 2021-07-27][src-r8161] · [Steam Discussions 2019][src-cpu] |
| M03 | CPU appears to guard or switch in player-locked states | Missions & CPU | Reported since 2023 | Diagnose first | Repeat as both player and CPU. Compare air guard, awakening and animation cancels. | [Steam 2021-08-03][src-r8081] · [Steam 2023-08-14][src-r1073] |
| M04 | CPU difficulty swings between retreat, guarding and bursts | Missions & CPU | Reported since 2023 | Discuss as option | Repeat one mission and chart behavior by phase separately from stat scaling. | [Steam 2023-03-18][src-r1410] · [Steam 2022-01-23][src-r4343] · [Steam 2021-08-03][src-r8081] |
| M05 | Prometheus difficulty spike encourages repetitive tactics | Missions & CPU | Older, unconfirmed | Discuss as option | Compare available mechanics, shields and combos with the previous chapter. Prefer clearer cues. | [Steam 2022-02-11][src-r3641] · [gamefaqs.gamespot.com 2019][src-hardboss] · [Steam 2021-02-05][src-r12479] |
| M06 | S-rank scoring pits time, combo and finish conditions against each other | Missions & CPU | Reported since 2023 | Discuss as option | Reconcile component scores per mission. Separate scoring bugs from demanding targets. | [Steam 2023-08-14][src-r1073] · [Steam 2021-03-12][src-r11790] · [Steam 2026-02-18][src-r116] |
| M07 | Pre-mission items appear to have no effect | Missions & CPU | Older, unconfirmed | Diagnose first | Run with and without an item. Track eligible fighter, stat and quantity consumed. | [Steam 2022-01-23][src-r4343] |
| M08 | Ability, support and J-Skill triggers are poorly explained | Missions & CPU | Reported since 2023 | Diagnose first | Check equipped character, active fighter, mode and wording. Clarify verified triggers. | [Steam 2026-01-19][src-r135] · [Steam 2021-05-23][src-r10025] |
| M09 | Level, currency and skill grinding stalls progression | Missions & CPU | Reported since 2023 | Discuss as option | Measure repeats needed from the suggested level. Separate rewards from difficulty. | [Steam 2023-08-03][src-r1095] · [Steam 2021-05-29][src-r9946] · [Steam 2025-06-19][src-r257] |
| M10 | Immediate roster access leaves little sense of progression | Missions & CPU | Preference or design | Discuss as option | Contrast with grind complaints. Preserve free selection and review optional challenge rewards. | [Steam 2025-07-23][src-r233] · [Steam Discussions 2019-03-03][src-t46] |
| M11 | Side missions repeat rescues and similar fights | Missions & CPU | Preference or design | Discuss as option | Group missions by objective. Review repetitive interactions before story changes. | [Steam 2026-01-19][src-r135] · [Steam 2021-05-23][src-r10025] · [gamespot.com 2019-02-15][src-gspot] |
| U01 | Hub navigation makes mission and battle counters hard to find | Navigation | Observed in part | Diagnose first | Two existing avatars started facing different counters in the 3D hub. Confirmed the extra navigation step. Route length and new-player confusion remain unmeasured. | [Steam 2023-03-18][src-r1410] · [Steam 2022-08-23][src-r2129] · [Steam 2021-12-05][src-r5961] · [JFCP 2026-12-13][src-local] |
| U02 | Menus ignore input until transitions finish | Navigation | Older, unconfirmed | Discuss as option | Time confirm and back inputs during transitions. Guard against accidental double activation. | [Steam 2021-08-03][src-r8081] |
| U03 | Exiting or changing connection mode requires extra title-screen steps | Navigation | Older, unconfirmed | Discuss as option | Trace current menu paths. Preserve save confirmation and safe exit. | [Steam 2021-08-03][src-r8081] · [Steam 2022-03-07][src-r3289] |
| U04 | End credits resist skipping or repeat after restarting | Navigation | Reported since 2023 | Discuss as option | Check first completion, replay and save timing. The opening shortcut only changes the title movie. End credits were not tested. | [Steam Discussions 2019-02-21][src-t35] · [Steam 2022-02-08][src-r3719] · [Steam reply 2026-01-23][src-t35later] · [JFCP 2026-12-13][src-local] |
| U05 | Some scenes still resist skipping or repeat on retry | Navigation | Changed, retest | Diagnose first | Steam added and revised skipping. Record scene ID, first view or retry and the prompt. | [Steam News 2019-02-21][src-n16] · [Steam News 2019-03-06][src-n13] · [Steam 2025-06-19][src-r257] |
| U06 | Long opening delays access to local play and settings | Navigation | Older, unconfirmed | Discuss as option | Time first launch to accessible settings and versus. Document the shortest supported path. | [Steam 2022-01-31][src-r4110] · [Steam 2022-01-04][src-r4834] · [Steam 2022-01-23][src-r4343] |
| L01 | Japanese voices exist but Japanese text is absent from Steam’s selector | Text & language | Local data only | Diagnose first | Local JA tables exist. Steam lists audio only. Test real UI and subtitles without changing voices. | [Steam Discussions 2019-02-15][src-textjp] · [Steam Support 2026-12-13][src-langsteam] · [JFCP 2026-12-13][src-textguide] |
| L02 | Hard to change interface and subtitles independently of audio | Text & language | Conflicting evidence | Diagnose first | Separate tool UI from game text. Compare all four variants after preview, restart and restore. | [Reddit 2020-11-14][src-subtitles] · [Steam Discussions 2019-02-15][src-textjp] · [JFCP 2026-12-13][src-textguide] |
| L03 | Traditional Chinese wording feels awkward or misleading | Text & language | Older, unconfirmed | Diagnose first | Collect screen, string ID and context. Check terminology before proposing corrections. | [Steam 2019-08-20][src-r18481] · [JFCP 2026-12-13][src-textguide] |
| L04 | Skill acquisition instructions confuse players | Text & language | Older, unconfirmed | Diagnose first | Compare store, mission rewards and descriptions. Separate mistranslation from omitted rules. | [Steam 2021-05-23][src-r10025] |
| L05 | Subtitles appear without audible dialogue | Audio | Conflicting evidence | Diagnose first | Check the same scene in each language for intentional text-only segments and audio faults. Diagnose only. | [Steam Discussions 2019-02-27][src-silent] · [Steam 2021-11-27][src-r6754] · [Steam 2022-02-03][src-r3969] |
| N01 | Quick Match is hard to populate | Online | Reported since 2023 | Outside scope | Steam players reported this in 2026. A retained mode does not guarantee a populated queue. | [Steam Discussions 2023-01-04][src-t192] · [Reddit 2026-09-02][src-latesearch] · [Steam 2026-02-18][src-r116] |
| N02 | Friend invites and private matches may fail | Online | Conflicting evidence | Outside scope | Success reports coexist with Xbox errors. Separate platforms before concluding a Steam outage. | [Reddit 2025-11-02][src-xbox] · [Steam reply 2026-07-04][src-t16later] · [Reddit 2025-04-28][src-friendly] |
| N03 | Match latency and unequal slowdown | Online | Reported since 2023 | Outside scope | Compare existing footage with local latency. Network issues do not establish an offline input bug. | [Steam Discussions 2024-05-14][src-t122] · [Steam 2023-02-06][src-r1512] · [Steam 2019-03-07][src-r19960] |
| N04 | Disconnects during matches or ultimates | Online | Older, unconfirmed | Outside scope | Distinguish opponent exits, disconnections and client crashes. No netcode changes planned. | [Steam 2021-12-02][src-r6140] · [Steam 2021-11-28][src-r6605] · [Steam 2019-03-28][src-r19715] |
| N05 | Challenge and invitation achievements are difficult after shutdown | Online | Conflicting evidence | Diagnose first | Separate lobby challenges from friendly battles. Do not assume every online achievement is unavailable. | [Steam Discussions 2025-12-31][src-t43] · [Steam Discussions 2025-06-03][src-t31] · [Reddit 2022-02-09][src-mpach] · [Reddit 2025-08-09][src-achievement] |
| I15 | Combat actions may reject mouse-button binding | Input | Conflicting evidence | Diagnose first | Menu navigation does not prove remapping. Test primary, side buttons and persistence. | [Steam 2022-02-04][src-r3910] · [dsogaming.com 2019][src-dso] |
| P23 | Shadowed areas look too dark at default brightness | PC stability & display | Conflicting evidence | Diagnose first | Compare fullscreen, borderless, post-processing and brightness. Do not assume HDR is responsible. | [Steam Discussions 2019-02-13][src-t112] · [Steam reply 2024-06-27][src-t112later] · [primagames.com 2019][src-prima] |
| C07 | Customization option appears to be missing | Avatar creation | Reported since 2023 | Diagnose first | Single 2024 report. Check prologue progress and menu placement before assuming removal. | [Steam Discussions 2024-12-31][src-t90] |
| Q06 | Saved replays are hard to find | Training & replays | Conflicting evidence | Diagnose first | Current menu and version warnings exist in data. Distinguish discovery, empty lists and incompatible files. | [Steam Discussions 2019-02-15][src-replay] · [Steam 2019-12-20][src-r17215] · [JFCP 2026-12-13][src-local] |
| M12 | Repeated attempts in a multi-phase boss fight feel costly | Missions & CPU | Preference or design | Discuss as option | Record retry location and delay per phase. Check checkpoints before difficulty. | [Steam 2021-02-05][src-r12479] · [gamefaqs.gamespot.com 2019][src-hardboss] |

<a id="p3"></a>

## P3 · Low

| ID | Reported issue | Area | Evidence status | Suggested fit | Assessment and next check | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| P21 | Anti-aliasing softens the image | PC stability & display | Older, unconfirmed | Discuss as option | Hold resolution and blur fixed. Check still and moving edges. | [Steam 2022-03-19][src-r3170] · [Steam 2021-06-26][src-r9231] |
| I13 | No obvious inverted camera control | Input | Conflicting evidence | Discuss as option | The build contains horizontal, vertical and inverted labels. Check device and mode. | [Steam 2021-12-11][src-r5805] · [JFCP 2026-12-13][src-local] |
| U07 | Victory screens and repeated ultimate cinematics drag | Navigation | Older, unconfirmed | Discuss as option | Measure post-match and in-fight sequences separately. Preserve combat timing. | [Steam 2021-08-03][src-r8081] |
| U08 | Support loadouts require repetitive per-character setup | Navigation | Older, unconfirmed | Discuss as option | Count repeated loadout steps. Consider clearer summaries before bulk changes. | [Steam 2021-05-23][src-r10025] |
| L06 | Speech, lip motion and cutscene timing do not align | Audio | Reported since 2023 | Diagnose first | Log start/end offset and FPS to separate fixed lip animation from playback drift. | [Steam 2023-01-01][src-r1624] · [Steam 2021-12-05][src-r5961] |
| L07 | No English dub | Audio | Preference or design | Outside scope | The project keeps the original voices. Limit language work to tools and game text. | [Steam 2021-11-18][src-r7071] · [Steam 2022-02-03][src-r3969] · [Steam Support 2026-12-13][src-langsteam] |
| L08 | Music repeats too often | Audio | Preference or design | Outside scope | Music preference. Replacement tracks are outside current scope. | [Steam 2026-01-19][src-r135] · [Steam 2021-05-01][src-r11181] · [Steam 2021-11-28][src-r6568] |
| L09 | Some character voices feel loud or repetitive | Audio | Preference or design | Outside scope | Distinguish duplicate triggers from taste. No changes to character recordings. | [Steam 2022-08-23][src-r2129] |
| C01 | Avatar sword style uses a generic energy blade | Avatar creation | Preference or design | Later expansion | Cosmetic expansion. Consider original or authorized assets only after combat fixes. | [Reddit 2021-03-15][src-custommoves] · [Reddit 2019-08-04][src-sword] · [Reddit 2020-10-26][src-cac] |
| C02 | Avatar fighting styles and transferable skills feel limited | Avatar creation | Preference or design | Later expansion | Separate style choices, learnable moves and compatibility. Defer new content. | [Steam Discussions 2024-05-05][src-t123] · [Steam 2021-05-23][src-r10025] · [Reddit 2020-10-26][src-cac] |
| C03 | Limited outfit mixing, recoloring and patterns | Avatar creation | Preference or design | Later expansion | Check existing variants. Defer cosmetic features and preserve ownership rules. | [Reddit 2020-08-18][src-caccos] · [Steam 2019-02-15][src-r22133] · [Steam 2021-08-03][src-r8081] |
| C04 | Avatar faces and hair reuse too many existing parts | Avatar creation | Preference or design | Later expansion | Inventory missing options. Defer to expansion without copying original assets. | [Steam 2019-08-20][src-r18481] · [Steam 2019-02-15][src-r21905] · [Steam 2023-02-06][src-r1512] |
| C05 | Avatar legs appear to clip during hub jumps | Avatar creation | Older, unconfirmed | Diagnose first | Compare body sizes, outfits and jump frames to isolate model-specific clipping. | [Steam 2019-02-15][src-r21905] |
| C06 | Awakened forms or move changes feel limited | Avatar creation | Preference or design | Later expansion | Document existing changes per fighter. New forms belong in an expansion. | [Steam 2021-05-02][src-r11036] · [Reddit 2022-01-27][src-awaken] · [Steam Discussions 2019-03-21][src-t47] |
| V01 | Story feels thin, repetitive and abrupt at the end | Story & roster | Preference or design | Outside scope | Record as narrative feedback. A campaign rewrite falls outside this patch. | [Steam 2025-01-26][src-r372] · [Steam 2026-02-19][src-r115] · [gamespot.com 2019-02-15][src-gspot] · [Steam 2021-08-03][src-r8081] |
| V02 | Few bespoke interactions between different series | Story & roster | Preference or design | Later expansion | Separate missing triggers from absent content. Defer extra scenes. | [Steam 2022-01-31][src-r4111] · [Steam 2025-07-18][src-r235] · [gamespot.com 2019-02-15][src-gspot] |
| V03 | Stiff cutscene motion and blank expressions | Visuals | Preference or design | Later expansion | Probe specific stuck poses or missing animations. Defer general reanimation. | [Steam 2024-07-16][src-r582] · [Steam 2023-02-14][src-r1491] · [Steam 2024-10-30][src-r461] · [pcgamer.com 2019-02-19][src-pcg] |
| V04 | Realistic environments clash with stylized characters | Visuals | Preference or design | Outside scope | An art-direction preference. Only investigate a concrete rendering defect. | [Steam 2025-10-26][src-r187] · [Steam 2023-01-01][src-r1624] · [Steam 2019-02-16][src-r21338] · [Reddit 2020][src-story0] |
| V05 | Bright effects and post-processing obscure combat cues | Visuals | Preference or design | Discuss as option | Compare cue visibility at high and low effects. Consider an optional reduction. | [Steam 2023-01-11][src-r1595] · [Steam 2022-03-19][src-r3170] |
| V06 | Goku’s form changes during his ultimate sequence | Visuals | Conflicting evidence | Diagnose first | Compare before and after the cinematic. Distinguish a scripted cut-in from a stuck form. | [Steam 2019-02-15][src-r21905] · [Reddit 2022-01-27][src-awaken] |
| V07 | Attacks lack a satisfying sense of impact | Visuals | Preference or design | Discuss as option | Pick a move and examine hit flash, camera and pause before touching damage. | [Steam 2019-02-15][src-r21905] · [Steam 2023-02-14][src-r1491] |
| V08 | The roster overrepresents a few franchises | Story & roster | Preference or design | Later expansion | Collect demand for later roster planning after confirmed defects are resolved. | [Steam 2026-05-06][src-r75] · [Steam Discussions 2019-03-03][src-t46] · [sukiaraba-game.jp 2019][src-jpvoice] |
| V09 | Too few playable women in the roster | Story & roster | Preference or design | Later expansion | Retain as a representation request. No unlicensed character commitment. | [Steam 2022-01-29][src-r4221] |
| V10 | Too few stages and sparse environmental detail | Story & roster | Preference or design | Later expansion | Defer new maps. Route specific wall, camera and collision defects to combat QA. | [Steam 2026-05-06][src-r75] · [Steam 2023-02-06][src-r1512] · [Steam 2019-02-15][src-r22241] |
| V11 | Players want single-character duels without tags or assists | Modes & rules | Preference or design | Later expansion | Distinguish one player per side from one fighter per side. Keep any variant optional. | [Steam 2021-11-25][src-r7008] · [Reddit 2020-07-12][src-battle] |
| V12 | Arcade, survival or gauntlet modes are missing | Modes & rules | Preference or design | Later expansion | Map overlap with existing missions. Consider new modes only after fixes. | [Steam 2021-05-23][src-r10025] · [Steam 2021-05-29][src-r9946] |
| V13 | Local players want separate or split-screen views | Modes & rules | Preference or design | Later expansion | Separate from controller assignment. Review performance and fairness before adding views. | [Steam 2022-11-27][src-r1771] · [Steam Discussions 2022-01-21][src-t189] |
| V14 | Cooperative human-versus-CPU play is requested | Modes & rules | Preference or design | Later expansion | Inventory existing local team rules before considering cooperative modes. | [Steam 2019-02-21][src-r20493] · [Steam Discussions 2023-12-15][src-t148] |
| V15 | Few offline challenges remain at max level | Modes & rules | Preference or design | Later expansion | Track endgame replayability separately from the loss of retired events. | [Steam 2021-08-03][src-r8081] · [Steam 2023-02-06][src-r1512] |
| V16 | Sanji cannot attack female opponents normally | Modes & rules | Preference or design | Outside scope | Treat as a reported character rule. Check only erroneous targeting or carryover after switching. | [Reddit 2020-08-01][src-sa] · [Reddit 2019-02-16][src-safemale] |
| V17 | DIO restricts daytime stage choices | Modes & rules | Preference or design | Outside scope | Repeat without DIO. Explain the restriction before considering a rule change. | [Reddit 2020-08-01][src-sa] · [Reddit 2020-03-11][src-diolevel] |
| N06 | Request for rollback netcode | Online | Preference or design | Outside scope | Network architecture request. Distinct from undoing local file changes. | [Steam Discussions 2026-12-08][src-t1] · [Steam 2022-03-19][src-r3170] |
| N07 | Request for a LAN option | Online | Preference or design | Later expansion | Inventory existing modes. No promise of restored services or new infrastructure. | [Steam Discussions 2022-01-21][src-t189] |
| V18 | Some avatar clothing meshes look distorted | Visuals | Reported since 2023 | Diagnose first | Record outfit, body and pose to distinguish taste from clipping. | [Steam 2024-09-04][src-r526] · [Steam 2019-02-15][src-r21905] |

<a id="p4"></a>

## P4 · Parked

| ID | Reported issue | Area | Evidence status | Suggested fit | Assessment and next check | Evidence |
| --- | --- | --- | --- | --- | --- | --- |
| N08 | Base game and DLC can no longer be purchased | Services & accounts | Service retired | Outside scope | Sales ended in February 2022. Keep owned-content failures separate. No files or unlockers. | [Bandai Namco 2021-11-16][src-shutdown] · [Steam 2026-08-24][src-r32] |
| N09 | Multiplayer lobby login is gone | Services & accounts | Service retired | Outside scope | Retired in August 2022. Distinguish lobby loss from failure to launch locally. | [Bandai Namco 2021-11-16][src-shutdown] · [Steam Discussions 2026-06-20][src-t16] |
| N10 | Ranked matches and leaderboards are unavailable | Services & accounts | Service retired | Outside scope | Officially retired. Separate non-ranked play. No restoration planned. | [Bandai Namco 2021-11-10][src-sunset] · [Bandai Namco 2021-11-16][src-shutdown] |
| N11 | Online events, clans and notice board ended | Services & accounts | Service retired | Outside scope | Check the service notice and original event period before diagnosing missing rewards. | [Bandai Namco 2021-11-16][src-shutdown] · [Steam News 2021-08-27][src-n0] |
| N12 | Premium shop, online store and reward claims are unavailable | Services & accounts | Service retired | Outside scope | Retired features. Distinguish the offline shop from premium and online counters. | [Bandai Namco 2021-11-16][src-shutdown] · [Steam 2026-08-24][src-r32] · [Steam 2021-05-23][src-r10025] |
| N13 | Claim that all online fighting ended | Services & accounts | Conflicting evidence | Outside scope | Official notice retains non-ranked play. Reachability, population and region are separate questions. | [Bandai Namco 2021-11-16][src-shutdown] · [Steam reply 2026-07-04][src-t16later] · [Reddit 2026-09-02][src-latesearch] |
| N14 | Rank losses outweighed gains | Services & accounts | Service retired | Outside scope | Historical scoring concern in a retired mode. No offline scoring change. | [Steam 2019-03-28][src-r19715] · [Reddit 2019-11-12][src-matchrank] · [Bandai Namco 2021-11-16][src-shutdown] |
| N15 | Disconnect losses or penalties fell on the wrong player | Services & accounts | Service retired | Outside scope | Penalties were adjusted, attribution was not proven fixed. Ranked consequences are historical. | [Steam 2019-07-06][src-r18711] · [Reddit 2019-10-12][src-fightfix] · [Steam News 2019-04-15][src-n12] |
| N16 | Ranked matchmaking paired uneven opponents | Services & accounts | Service retired | Outside scope | Similar-rank search changed before shutdown. Keep Quick Match separate. | [Steam 2021-05-08][src-r10497] · [Steam News 2019-04-15][src-n12] · [Bandai Namco 2021-11-16][src-shutdown] |
| N17 | Players report unexpected account bans | Services & accounts | Older, unconfirmed | Outside scope | Reviews cannot establish wrongful bans. Refer to official support. No account changes. | [Steam 2022-06-05][src-r2579] · [Steam 2022-02-19][src-r3502] · [Steam 2021-12-26][src-r5457] |
| N18 | Allegations of cheating and deliberate lag in ranked | Services & accounts | Service retired | Outside scope | Allegations only. No proven cause. Retired ranked play is outside this offline patch. | [Steam 2021-12-03][src-r6075] · [Bandai Namco 2021-11-16][src-shutdown] |
| H01 | Launch complaint that no story cutscenes can be skipped | Historical & platform | Historical claim superseded | Archive | Steam 1.01 added skipping and 1.03 revised it. See U04/05 for exceptions. | [Steam 2019-02-15][src-r22061] · [Steam News 2019-02-21][src-n16] · [Steam News 2019-03-06][src-n13] |
| H02 | Claim that rematches were never added | Historical & platform | Historical claim superseded | Archive | Rematches were announced in 2019. The build has request and limit labels. Check per mode. | [Steam 2019-03-02][src-r20080] · [Reddit 2019-06-24][src-matchold] · [finalweapon.net 2019-08-22][src-matchadd] · [JFCP 2026-12-13][src-local] |
| H03 | Specific November 2020 game-access incident | Historical & platform | Historical claim superseded | Archive | Officially resolved November 12. New launch failures need their own diagnosis. | [Steam News 2020-11-06][src-n5] · [Steam News 2020-11-12][src-n4] |
| H04 | Spring 2021 Steam online access outage | Historical & platform | Historical claim superseded | Archive | Restoration announced May 7, 2021. Separate from the 2022 service changes. | [Steam 2021-04-30][src-r11204] · [Steam News 2021-05-07][src-n1] |
| H05 | August 2019 server error terminated online sessions | Historical & platform | Historical claim superseded | Archive | Emergency maintenance addressed that incident only. Other disconnects remain separate. | [Steam News 2019-08-23][src-n9] |
| H06 | One recurring startup-freeze report | Historical & platform | Conflicting evidence | Archive | Reporter attributed recovery to reducing background load. Do not generalize to other freezes. | [Steam Discussions 2023-02-20][src-t196] |
| H07 | Claim that PC bindings cannot be changed | Historical & platform | Conflicting evidence | Diagnose first | Rebinding reports and settings labels contradict this. Check early access and mouse keys separately. | [Steam 2022-06-30][src-r2415] · [Steam 2022-01-23][src-r4343] · [Steam Discussions 2019][src-tabs] · [JFCP 2026-12-13][src-local] |
| H08 | Claim that no training mode exists | Historical & platform | Conflicting evidence | Diagnose first | Player reports and training settings contradict this. Missing features remain in Q01. | [Steam 2021-06-16][src-r9746] · [Reddit 2021-06-12][src-trainer] · [JFCP 2026-12-13][src-local] |
| H09 | Request for no time limit in free battles | Historical & platform | Conflicting evidence | Diagnose first | Local counter data includes a timer and no-limit entry. Verify actual mode availability. | [Reddit 2020-07-12][src-battle] · [JFCP 2026-12-13][src-local] |
| H10 | Ultimate Edition assumed to include Character Pass 2 | Historical & platform | Conflicting evidence | Diagnose first | Check purchase records per pass. Separately sold content is not automatically a defect. | [Steam Discussions 2022-01-03][src-dlcpass] · [Steam Discussions 2025-01-16][src-t76] · [Bandai Namco 2021-11-16][src-shutdown] |
| H11 | Switch frame drops, slow motion and input lag | Historical & platform | Other platform | Outside scope | Do not count console behavior as Windows 11 evidence. See P11 for PC slowdown. | [Reddit 2025-04-26][src-switchfps] · [Reddit 2020-10-31][src-coopswitch] · [Reddit 2024-07-16][src-platformsd] |
| H12 | Console migration, DLC or regional language restrictions | Historical & platform | Other platform | Outside scope | Platform context only. Steam saves, owned content and language are tracked separately. | [Reddit 2022-02-25][src-ps5save] · [Reddit 2025-09-08][src-jpdisc] |
| H13 | Launch price felt too high for the content, requests for a cheaper relisting | Historical & platform | Preference or design | Outside scope | Pricing and relisting belong to the publisher. The patch supplies neither the game nor keys. | [Steam 2023-02-05][src-r1515] · [Steam 2021-12-30][src-r5151] · [Steam 2021-05-23][src-r10025] · [Bandai Namco 2021-11-16][src-shutdown] |
| H14 | Blue transformations thought to be removed | Historical & platform | Conflicting evidence | Diagnose first | Replies report success. Check meter level and activation method before diagnosing. | [Steam Discussions 2023-04-14][src-t186] · [Steam reply 2023-04-15][src-t186later] · [Steam Discussions 2019-03-21][src-t47] |
| H15 | Steam Deck startup and compatibility complaints | Historical & platform | Other platform | Outside scope | Track separately from Windows 11 x64. No compatibility commitment. | [Steam Discussions 2026-05-31][src-t18] · [Steam Discussions 2023-01-16][src-t101] |
| N19 | A previously purchased copy reportedly vanished from the library | Services & accounts | Reported since 2023 | Outside scope | Delisting alone does not establish lost ownership. Steam support handles purchase records. | [Steam Discussions 2023-05-03][src-t178] · [Bandai Namco 2021-11-16][src-shutdown] |
| N20 | Suspicious mobility or cheating reported in Quick Match | Services & accounts | Older, unconfirmed | Outside scope | Separate from retired ranked play. No verified cause or online intervention. | [Steam Discussions 2022-10-27][src-t219] |

Jump Force Community Patch by gamesplayer0813

[src-GBC]: https://www.reddit.com/r/jumpforce/comments/10j1bxm
[src-switch]: https://www.reddit.com/r/jumpforce/comments/jlui3d
[src-jf]: https://github.com/gamesplayer0813/JumpForceCommunityPatch/blob/d39d0148e15b3ce616cff6fee690b4dd6648b7d7/docs/GBC.md
[src-astaclose]: https://www.reddit.com/r/jumpforce/comments/pvzz2z
[src-astatrack]: https://www.reddit.com/r/jumpforce/comments/hjgial
[src-plan]: https://github.com/gamesplayer0813/JumpForceCommunityPatch/blob/d39d0148e15b3ce616cff6fee690b4dd6648b7d7/docs/ROADMAP.md
[src-savepc]: https://steamcommunity.com/app/816020/discussions/0/1639787494950740522/
[src-lost]: https://steamcommunity.com/app/816020/discussions/0/3192489172311118021/
[src-r20747]: https://steamcommunity.com/profiles/76561198373536683/recommended/816020/
[src-corrupt]: https://steamcommunity.com/app/816020/discussions/0/3247562523072233794/
[src-r21130]: https://steamcommunity.com/profiles/76561198049946460/recommended/816020/
[src-local]: https://github.com/gamesplayer0813/JumpForceCommunityPatch/blob/main/feedback/EVIDENCE.md
[src-r834]: https://steamcommunity.com/profiles/76561199031675089/recommended/816020/
[src-t11]: https://steamcommunity.com/app/816020/discussions/0/585059318369374942/
[src-t64]: https://steamcommunity.com/app/816020/discussions/0/591766704612250530/
[src-t44]: https://steamcommunity.com/app/816020/discussions/0/786567613838897795/
[src-t13]: https://steamcommunity.com/app/816020/discussions/0/591780152569120944/
[src-t91]: https://steamcommunity.com/app/816020/discussions/0/4630359023402735502/
[src-t75]: https://steamcommunity.com/app/816020/discussions/0/800059836888809736/
[src-t175]: https://steamcommunity.com/app/816020/discussions/0/3841054241374136817/
[src-r3983]: https://steamcommunity.com/profiles/76561198985201665/recommended/816020/
[src-prologue]: https://steamcommunity.com/app/816020/discussions/0/1796278072847706555/
[src-afterfight]: https://steamcommunity.com/app/816020/discussions/0/4911755446828401189/
[src-r9737]: https://steamcommunity.com/profiles/76561198042154433/recommended/816020/
[src-t141]: https://steamcommunity.com/app/816020/discussions/0/1736632956574361136/
[src-r4047]: https://steamcommunity.com/profiles/76561198192226842/recommended/816020/
[src-r19415]: https://steamcommunity.com/profiles/76561198031491101/recommended/816020/
[src-r20744]: https://steamcommunity.com/profiles/76561198151193377/recommended/816020/
[src-r162]: https://steamcommunity.com/profiles/76561198058613323/recommended/816020/
[src-dlcmissing]: https://steamcommunity.com/discussions/forum/29/3004429475625660334/
[src-shutdown]: https://en.bandainamcoent.eu/jump-force/news/jump-force-end-of-sales-and-online-service
[src-battle]: https://www.reddit.com/r/jumpforce/comments/hpoakp
[src-assist]: https://www.reddit.com/r/jumpforce/comments/d4tr02
[src-chain]: https://www.reddit.com/r/jumpforce/comments/rx2jnu
[src-toguro]: https://steamcommunity.com/app/816020/discussions/0/3006682619655545661/
[src-solo]: https://www.reddit.com/r/jumpforce/comments/d580fc
[src-illus]: https://www.reddit.com/r/jumpforce/comments/cq9t7l
[src-r59]: https://steamcommunity.com/profiles/76561199075444038/recommended/816020/
[src-r4110]: https://steamcommunity.com/profiles/76561198844941438/recommended/816020/
[src-astamap]: https://www.reddit.com/r/jumpforce/comments/pwre1w
[src-r843]: https://steamcommunity.com/profiles/76561198302811392/recommended/816020/
[src-r4772]: https://steamcommunity.com/profiles/76561199151125002/recommended/816020/
[src-r4822]: https://steamcommunity.com/profiles/76561198444960175/recommended/816020/
[src-r1271]: https://steamcommunity.com/profiles/76561199198416873/recommended/816020/
[src-r6914]: https://steamcommunity.com/profiles/76561198287357807/recommended/816020/
[src-r9335]: https://steamcommunity.com/profiles/76561198816366610/recommended/816020/
[src-slow]: https://steamcommunity.com/app/816020/discussions/0/3247562523070879131/
[src-r5007]: https://steamcommunity.com/profiles/76561199168802751/recommended/816020/
[src-r1018]: https://steamcommunity.com/profiles/76561198872321531/recommended/816020/
[src-hitch]: https://steamcommunity.com/app/816020/discussions/0/3247565033755091035/
[src-t173]: https://steamcommunity.com/app/816020/discussions/0/7318962605497027165/
[src-r1219]: https://steamcommunity.com/profiles/76561198367636679/recommended/816020/
[src-t107]: https://steamcommunity.com/app/816020/discussions/0/1777136225044416818/
[src-t131]: https://steamcommunity.com/app/816020/discussions/0/3247562523075993055/
[src-controllers]: https://steamcommunity.com/app/816020/discussions/0/3247562523077888783/
[src-t131later]: https://steamcommunity.com/app/816020/discussions/0/3247562523075993055/
[src-t52]: https://steamcommunity.com/app/816020/discussions/0/591771170072708353/
[src-t130]: https://steamcommunity.com/app/816020/discussions/0/3763356482615403754/
[src-t129]: https://steamcommunity.com/app/816020/discussions/0/3826414483629707606/
[src-r4834]: https://steamcommunity.com/profiles/76561198953927005/recommended/816020/
[src-dso]: https://www.dsogaming.com/articles/jump-force-runs-really-smooth-on-the-pc-but-suffers-from-console-porting-issues/
[src-r1874]: https://steamcommunity.com/profiles/76561198020798482/recommended/816020/
[src-r12033]: https://steamcommunity.com/profiles/76561198383213154/recommended/816020/
[src-r17881]: https://steamcommunity.com/profiles/76561198833622152/recommended/816020/
[src-r8081]: https://steamcommunity.com/profiles/76561198063313017/recommended/816020/
[src-kakashi]: https://www.reddit.com/r/jumpforce/comments/nzfg7w
[src-dio]: https://www.reddit.com/r/jumpforce/comments/hdglml
[src-big]: https://www.reddit.com/r/jumpforce/comments/gw3kut
[src-rthree]: https://www.reddit.com/r/jumpforce/comments/glauu4
[src-r3late]: https://www.reddit.com/r/jumpforce/comments/1epd9od
[src-escapeult]: https://www.reddit.com/r/jumpforce/comments/p3sbpa
[src-escape]: https://www.reddit.com/r/jumpforce/comments/uskbi8
[src-switchdodge]: https://www.reddit.com/r/jumpforce/comments/j38og9
[src-r11790]: https://steamcommunity.com/profiles/76561198219572329/recommended/816020/
[src-r8161]: https://steamcommunity.com/profiles/76561198093265381/recommended/816020/
[src-combo]: https://www.reddit.com/r/jumpforce/comments/obibkh
[src-giorno]: https://www.reddit.com/r/jumpforce/comments/ood56b
[src-aizen]: https://www.reddit.com/r/jumpforce/comments/tcn2m6/most_broken_character_in_your_opinion_and_why/
[src-ichigo]: https://www.reddit.com/r/jumpforce/comments/k0f41l
[src-r1161]: https://steamcommunity.com/profiles/76561199113270890/recommended/816020/
[src-r2129]: https://steamcommunity.com/profiles/76561198298470536/recommended/816020/
[src-r2818]: https://steamcommunity.com/profiles/76561198089076758/recommended/816020/
[src-t88]: https://steamcommunity.com/app/816020/discussions/0/600766842748855445/
[src-r18711]: https://steamcommunity.com/profiles/76561198060710008/recommended/816020/
[src-dark]: https://www.reddit.com/r/jumpforce/comments/kh62z8
[src-patch205]: https://www.bandainamcoent.com/news/jf-patch-v2-05-ps4-x1-pc
[src-nerfday]: https://www.reddit.com/r/jumpforce/comments/l6pnc7
[src-darkCaC]: https://www.reddit.com/r/jumpforce/comments/l6rs1u
[src-annoy]: https://www.reddit.com/r/jumpforce/comments/p2fbuu
[src-patch102]: https://en.bandainamcoent.eu/jump-force/news/jump-force-patch-note
[src-spam]: https://www.reddit.com/r/jumpforce/comments/gb7jmx
[src-patchreact]: https://www.reddit.com/r/jumpforce/comments/l6y5x4
[src-r257]: https://steamcommunity.com/profiles/76561198158372994/recommended/816020/
[src-weak]: https://www.reddit.com/r/jumpforce/comments/iz7ee0
[src-recovery]: https://www.reddit.com/r/jumpforce/comments/g18zjg
[src-fightfix]: https://www.reddit.com/r/jumpforce/comments/dh143m
[src-rework]: https://www.reddit.com/r/jumpforce/comments/ej8bk5
[src-r5866]: https://steamcommunity.com/profiles/76561198018974513/recommended/816020/
[src-r167]: https://steamcommunity.com/profiles/76561198050587501/recommended/816020/
[src-r5805]: https://steamcommunity.com/profiles/76561197964472049/recommended/816020/
[src-r581]: https://steamcommunity.com/profiles/76561198370979123/recommended/816020/
[src-prima]: https://primagames.com/featured/jump-force-pc-technical-review
[src-uw]: https://steamcommunity.com/app/816020/discussions/0/1777136225045717369/
[src-r4151]: https://steamcommunity.com/profiles/76561198351757099/recommended/816020/
[src-r10033]: https://steamcommunity.com/profiles/76561198037933193/recommended/816020/
[src-resolution]: https://steamcommunity.com/app/816020/discussions/0/3247562523089123742/
[src-t170]: https://steamcommunity.com/app/816020/discussions/0/3247562523070816304/
[src-t218]: https://steamcommunity.com/app/816020/discussions/0/3461605794238010609/
[src-r1202]: https://steamcommunity.com/profiles/76561198103076788/recommended/816020/
[src-r135]: https://steamcommunity.com/profiles/76561198044454539/recommended/816020/
[src-n16]: https://steamcommunity.com/games/816020/announcements/detail/1771508274896333997
[src-r6893]: https://steamcommunity.com/profiles/76561197975024178/recommended/816020/
[src-r133]: https://steamcommunity.com/profiles/76561198132057346/recommended/816020/
[src-t130later]: https://steamcommunity.com/app/816020/discussions/0/3763356482615403754/
[src-sysmenu]: https://steamcommunity.com/app/816020/discussions/0/1777136225045011948/
[src-r1184]: https://steamcommunity.com/profiles/76561198053296354/recommended/816020/
[src-r6530]: https://steamcommunity.com/profiles/76561198067191123/recommended/816020/
[src-keyboard]: https://steamcommunity.com/app/816020/discussions/0/3247562523071152176/
[src-r5359]: https://steamcommunity.com/profiles/76561199109849393/recommended/816020/
[src-r4804]: https://steamcommunity.com/profiles/76561198112274199/recommended/816020/
[src-r6727]: https://steamcommunity.com/profiles/76561198294211858/recommended/816020/
[src-t213]: https://steamcommunity.com/app/816020/discussions/0/5427423328674862116/
[src-t62]: https://steamcommunity.com/app/816020/discussions/0/591777966325900628/
[src-r775]: https://steamcommunity.com/profiles/76561198066062627/recommended/816020/
[src-r1477]: https://steamcommunity.com/profiles/76561198048847827/recommended/816020/
[src-teams]: https://steamcommunity.com/app/816020/discussions/0/1777136225045150362/
[src-switchTeam]: https://www.reddit.com/r/jumpforce/comments/jtqmve
[src-t70]: https://steamcommunity.com/app/816020/discussions/0/591772621004092265/
[src-t70later]: https://steamcommunity.com/app/816020/discussions/0/591772621004092265/
[src-r5]: https://steamcommunity.com/profiles/76561198997589422/recommended/816020/
[src-r4453]: https://steamcommunity.com/profiles/76561198025129201/recommended/816020/
[src-r9946]: https://steamcommunity.com/profiles/76561198401745712/recommended/816020/
[src-counter]: https://www.reddit.com/r/jumpforce/comments/ms6l5d
[src-stamina]: https://www.reddit.com/r/jumpforce/comments/iksxys
[src-r1554]: https://steamcommunity.com/profiles/76561198828061254/recommended/816020/
[src-r75]: https://steamcommunity.com/profiles/76561199160565784/recommended/816020/
[src-r1508]: https://steamcommunity.com/profiles/76561198888357524/recommended/816020/
[src-custommoves]: https://www.reddit.com/r/jumpforce/comments/m5l7rb
[src-caccos]: https://www.reddit.com/r/jumpforce/comments/ibserw
[src-cac]: https://www.reddit.com/r/jumpforce/comments/jia4ak
[src-r6274]: https://steamcommunity.com/profiles/76561198830116683/recommended/816020/
[src-r192]: https://steamcommunity.com/profiles/76561198367471798/recommended/816020/
[src-r20751]: https://steamcommunity.com/profiles/76561198026571777/recommended/816020/
[src-r15629]: https://steamcommunity.com/profiles/76561198045705781/recommended/816020/
[src-trainer]: https://www.reddit.com/r/jumpforce/comments/ny3wvj
[src-r4925]: https://steamcommunity.com/profiles/76561198305015404/recommended/816020/
[src-r10025]: https://steamcommunity.com/profiles/76561198117123663/recommended/816020/
[src-r19715]: https://steamcommunity.com/profiles/76561198112097656/recommended/816020/
[src-r210]: https://steamcommunity.com/profiles/76561199173568680/recommended/816020/
[src-r1095]: https://steamcommunity.com/profiles/76561198313106937/recommended/816020/
[src-r526]: https://steamcommunity.com/profiles/76561198394829457/recommended/816020/
[src-r1073]: https://steamcommunity.com/profiles/76561198875029210/recommended/816020/
[src-cpu]: https://steamcommunity.com/app/816020/discussions/0/3247562523080991762/
[src-r1410]: https://steamcommunity.com/profiles/76561198846148044/recommended/816020/
[src-r4343]: https://steamcommunity.com/profiles/76561198305594716/recommended/816020/
[src-r3641]: https://steamcommunity.com/profiles/76561198285554536/recommended/816020/
[src-hardboss]: https://gamefaqs.gamespot.com/boards/241023-jump-force/77501949
[src-r12479]: https://steamcommunity.com/profiles/76561198311267844/recommended/816020/
[src-r116]: https://steamcommunity.com/profiles/76561198102118441/recommended/816020/
[src-r233]: https://steamcommunity.com/profiles/76561198032261623/recommended/816020/
[src-t46]: https://steamcommunity.com/app/816020/discussions/0/1841314700711936465/
[src-gspot]: https://www.gamespot.com/reviews/jump-force-review-shonen-through-and-through/1900-6417089/
[src-r5961]: https://steamcommunity.com/profiles/76561198859128113/recommended/816020/
[src-r3289]: https://steamcommunity.com/profiles/76561198135411497/recommended/816020/
[src-t35]: https://steamcommunity.com/app/816020/discussions/0/1796278072827778497/
[src-r3719]: https://steamcommunity.com/profiles/76561198135421472/recommended/816020/
[src-t35later]: https://steamcommunity.com/app/816020/discussions/0/1796278072827778497/
[src-n13]: https://steamcommunity.com/games/816020/announcements/detail/1812041940027335998
[src-textjp]: https://steamcommunity.com/app/816020/discussions/0/3247562523072258070/
[src-langsteam]: https://help.steampowered.com/en/wizard/HelpWithGameTechnicalIssue?appid=816020
[src-textguide]: https://github.com/gamesplayer0813/JumpForceCommunityPatch/blob/d39d0148e15b3ce616cff6fee690b4dd6648b7d7/docs/LANGUAGES.md
[src-subtitles]: https://www.reddit.com/r/jumpforce/comments/ju1c0h
[src-r18481]: https://steamcommunity.com/profiles/76561198092725484/recommended/816020/
[src-silent]: https://steamcommunity.com/app/816020/discussions/0/1841314700696886785/
[src-r6754]: https://steamcommunity.com/profiles/76561197995186873/recommended/816020/
[src-r3969]: https://steamcommunity.com/profiles/76561198042130595/recommended/816020/
[src-t192]: https://steamcommunity.com/app/816020/discussions/0/3731828074701036938/
[src-latesearch]: https://www.reddit.com/r/jumpforce/comments/1w5amwr/finding_online_matches/
[src-xbox]: https://www.reddit.com/r/jumpforce/comments/1om8qyg
[src-t16later]: https://steamcommunity.com/app/816020/discussions/0/563659924718236757/
[src-friendly]: https://www.reddit.com/r/jumpforce/comments/1ka3fjm
[src-t122]: https://steamcommunity.com/app/816020/discussions/0/4358999171577218098/
[src-r1512]: https://steamcommunity.com/profiles/76561198268230024/recommended/816020/
[src-r19960]: https://steamcommunity.com/profiles/76561198093526149/recommended/816020/
[src-r6140]: https://steamcommunity.com/profiles/76561198404184510/recommended/816020/
[src-r6605]: https://steamcommunity.com/profiles/76561198988428621/recommended/816020/
[src-t43]: https://steamcommunity.com/app/816020/discussions/0/688619659067402473/
[src-t31]: https://steamcommunity.com/app/816020/discussions/0/591773084833316133/
[src-mpach]: https://www.reddit.com/r/jumpforce/comments/soh6jd
[src-achievement]: https://www.reddit.com/r/jumpforce/comments/1mlmrtk
[src-r3910]: https://steamcommunity.com/profiles/76561198352747940/recommended/816020/
[src-t112]: https://steamcommunity.com/app/816020/discussions/0/1780514838719958349/
[src-t112later]: https://steamcommunity.com/app/816020/discussions/0/1780514838719958349/
[src-t90]: https://steamcommunity.com/app/816020/discussions/0/591759121392369674/
[src-replay]: https://steamcommunity.com/app/816020/discussions/0/3247562523073695751/
[src-r17215]: https://steamcommunity.com/profiles/76561198983656770/recommended/816020/
[src-r3170]: https://steamcommunity.com/profiles/76561198102530450/recommended/816020/
[src-r9231]: https://steamcommunity.com/profiles/76561198159125525/recommended/816020/
[src-r1624]: https://steamcommunity.com/profiles/76561199037086371/recommended/816020/
[src-r7071]: https://steamcommunity.com/profiles/76561198098269473/recommended/816020/
[src-r11181]: https://steamcommunity.com/profiles/76561198121828455/recommended/816020/
[src-r6568]: https://steamcommunity.com/profiles/76561198396407554/recommended/816020/
[src-sword]: https://www.reddit.com/r/jumpforce/comments/cm2et2
[src-t123]: https://steamcommunity.com/app/816020/discussions/0/4357872562124581580/
[src-r22133]: https://steamcommunity.com/profiles/76561198115206555/recommended/816020/
[src-r21905]: https://steamcommunity.com/profiles/76561198804159300/recommended/816020/
[src-r11036]: https://steamcommunity.com/profiles/76561198171409801/recommended/816020/
[src-awaken]: https://www.reddit.com/r/jumpforce/comments/sdl1j4
[src-t47]: https://steamcommunity.com/app/816020/discussions/0/1848072002752136426/
[src-r372]: https://steamcommunity.com/profiles/76561198034969266/recommended/816020/
[src-r115]: https://steamcommunity.com/profiles/76561198142234142/recommended/816020/
[src-r4111]: https://steamcommunity.com/profiles/76561198294563337/recommended/816020/
[src-r235]: https://steamcommunity.com/profiles/76561198120081030/recommended/816020/
[src-r582]: https://steamcommunity.com/profiles/76561199022176332/recommended/816020/
[src-r1491]: https://steamcommunity.com/profiles/76561198145979601/recommended/816020/
[src-r461]: https://steamcommunity.com/profiles/76561198157184918/recommended/816020/
[src-pcg]: https://www.pcgamer.com/jump-force-review/
[src-r187]: https://steamcommunity.com/profiles/76561198259833126/recommended/816020/
[src-r21338]: https://steamcommunity.com/profiles/76561198043941482/recommended/816020/
[src-story0]: https://www.reddit.com/r/jumpforce/comments/gsy2h1
[src-r1595]: https://steamcommunity.com/profiles/76561198263403105/recommended/816020/
[src-jpvoice]: https://sukiaraba-game.jp/?p=22853
[src-r4221]: https://steamcommunity.com/profiles/76561198044309076/recommended/816020/
[src-r22241]: https://steamcommunity.com/profiles/76561198144997989/recommended/816020/
[src-r7008]: https://steamcommunity.com/profiles/76561198106302863/recommended/816020/
[src-r1771]: https://steamcommunity.com/profiles/76561199212199548/recommended/816020/
[src-t189]: https://steamcommunity.com/app/816020/discussions/0/3186860850589451641/
[src-r20493]: https://steamcommunity.com/profiles/76561198003579377/recommended/816020/
[src-t148]: https://steamcommunity.com/app/816020/discussions/0/4030222834113447464/
[src-sa]: https://www.reddit.com/r/jumpforce/comments/i1xou9
[src-safemale]: https://www.reddit.com/r/GamingDetails/comments/ar9agv/in_jump_force_sanji_will_do_absolutely_no_damage/
[src-diolevel]: https://www.reddit.com/r/jumpforce/comments/fgs2eb
[src-t1]: https://steamcommunity.com/app/816020/discussions/0/570430867770782708/
[src-r32]: https://steamcommunity.com/profiles/76561198118846962/recommended/816020/
[src-t16]: https://steamcommunity.com/app/816020/discussions/0/563659924718236757/
[src-sunset]: https://www.bandainamcoent.com/news/jump-force-sunsetting-announcement
[src-n0]: https://steamcommunity.com/games/816020/announcements/detail/2985311539506892677
[src-matchrank]: https://www.reddit.com/r/jumpforce/comments/dv7hbo
[src-n12]: https://steamcommunity.com/games/816020/announcements/detail/3290351778406843983
[src-r10497]: https://steamcommunity.com/profiles/76561198915339483/recommended/816020/
[src-r2579]: https://steamcommunity.com/profiles/76561198086561741/recommended/816020/
[src-r3502]: https://steamcommunity.com/profiles/76561198241752296/recommended/816020/
[src-r5457]: https://steamcommunity.com/profiles/76561198074785507/recommended/816020/
[src-r6075]: https://steamcommunity.com/profiles/76561198810760760/recommended/816020/
[src-r22061]: https://steamcommunity.com/profiles/76561198130650657/recommended/816020/
[src-r20080]: https://steamcommunity.com/profiles/76561198020713665/recommended/816020/
[src-matchold]: https://www.reddit.com/r/jumpforce/comments/c4ivna
[src-matchadd]: https://finalweapon.net/2019/08/22/jump-force-finally-adds-a-rematch-button-six-months-later/
[src-n5]: https://steamcommunity.com/games/816020/announcements/detail/2959389117161502805
[src-n4]: https://steamcommunity.com/games/816020/announcements/detail/2942501252544751946
[src-r11204]: https://steamcommunity.com/profiles/76561198447117645/recommended/816020/
[src-n1]: https://steamcommunity.com/games/816020/announcements/detail/3101268992900138120
[src-n9]: https://steamcommunity.com/games/816020/announcements/detail/1612772870289589121
[src-t196]: https://steamcommunity.com/app/816020/discussions/0/3775742435230088599/
[src-r2415]: https://steamcommunity.com/profiles/76561198877710658/recommended/816020/
[src-tabs]: https://steamcommunity.com/app/816020/discussions/0/3247562523072286197/
[src-r9746]: https://steamcommunity.com/profiles/76561199106130375/recommended/816020/
[src-dlcpass]: https://steamcommunity.com/app/816020/discussions/0/3192488845076026622/
[src-t76]: https://steamcommunity.com/app/816020/discussions/0/578249790940269202/
[src-switchfps]: https://www.reddit.com/r/jumpforce/comments/1k8hq4m
[src-coopswitch]: https://www.reddit.com/r/jumpforce/comments/jlqsvd
[src-platformsd]: https://www.reddit.com/r/jumpforce/comments/1e4wuoy
[src-ps5save]: https://www.reddit.com/r/jumpforce/comments/t12l25
[src-jpdisc]: https://www.reddit.com/r/jumpforce/comments/1nbdg2c
[src-r1515]: https://steamcommunity.com/profiles/76561198355893873/recommended/816020/
[src-r5151]: https://steamcommunity.com/profiles/76561198268190565/recommended/816020/
[src-t186]: https://steamcommunity.com/app/816020/discussions/0/5440953210414217640/
[src-t186later]: https://steamcommunity.com/app/816020/discussions/0/5440953210414217640/
[src-t18]: https://steamcommunity.com/app/816020/discussions/0/657108053777274713/
[src-t101]: https://steamcommunity.com/app/816020/discussions/0/5946474365644629015/
[src-t178]: https://steamcommunity.com/app/816020/discussions/0/3826414483625679026/
[src-t219]: https://steamcommunity.com/app/816020/discussions/0/3461605794223541323/
