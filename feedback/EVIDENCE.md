# How the feedback list was assembled

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

**2026-12-13 · JUMP FORCE · Windows 11 x64 · Steam 816020 · build 8523149**

**简体中文**：清单按建议核查优先级排序。每条都是待评审的反馈或需求。按评价编号去重并用多语言关键词筛查，再人工选读具体例子。主题命中可为好评或反例，不能当投票。初次静态核查只验证文字、文件与条件。后续实测确认不同角色的大厅起点不同，未测量实际绕路时间。未复现不等于已修复。

**繁體中文**：清單依建議查證順序排列。每筆都是待審查的回饋或需求。以評論編號去重，先按多語關鍵字篩查，再選讀具體案例。提及主題也可能是好評或反例，不能當成票數。初次靜態查證只核對文字、檔案與條件。後續實測確認不同角色的大廳起點不同，未測量路程時間。未重現不代表已修正。

**日本語**：確認優先度の提案です。レビュー ID で重複を除き、多言語のキーワードで候補を探して個別の事例を読みました。言及には好意的な意見や反例も含まれ、投票数ではありません。最初はテキスト、ファイル、分岐条件を調べました。その後の検証でロビーの開始位置に差がありました。所要時間は未測定です。再現しないことは修正済みの証明にはなりません。

## Follow-up on Steam 3.02

- **U01** · Two existing avatars faced different facilities in the original hub. Loose files had no effect. The paired offline test reached the native offline, mission, shop, upgrade and J-Skill screens without walking. A separate fade test hid the hub behind questions and restored it on cancel. The hub still loads. Keeping the fade through the training counter hid 3D previews on character select, so the menu restores the scene before handing off. Travel time and performance remain unmeasured.
- **P01 and P03** · The game reached the title in the baseline and after cleanup. A separate unsigned experimental archive stopped the process before the title. The engine identified a missing signature. Neither an unmodified startup fault nor a version mismatch was reproduced here.
- **U04** · The optional short opening affected only the title movie. No end-credit behavior was tested.
- **G01** · The [controlled trial](../docs/GBC.md) used a scripted 1v1. The reference broke guard after an immediate blocked opener. The candidate blocked the immediate follow-up and preserved a neutral and delayed charged break. A diagnostic on the non-break exit also fired. These results do not verify the reported multi-hit character switch. Keep [the last locked and first free frames](../playtest/index.html#GBC-04), real switches, assists, overlapping locks, jumping breaks and post-contact control as separate checks.
- **A01** · [Skill and motion checks](../jfcp/asta.py) map skill 42003 to flow 341. Its approach contains no contact event and the loop has one. The stationary close setup and a scripted jump-timing setup displayed 104 hits and a skill seal with both the original and the one-bit experiment. Actual contact height was not measured. The overshoot remains unconfirmed in these two setups. [Test lateral offsets, walls and height](../docs/ROADMAP.md#asta-investigation) separately.

The installation already used a custom launcher. All starts went through Steam. The test sessions left that launcher in place. These observations did not change anyone's saved triage decisions. See the [test notes](../docs/MENU.md).

## What a row represents

A row is a distinct, reviewable claim or request. Several reports can support one row. One report can raise several separate questions. Separate a player’s symptom from the explanation they propose. An unusual animation on block, actual loss of guard and loss of stamina require different observations.

The first pass covers 194 items and 265 distinct URLs, including four project references. These are selected examples, not an exhaustive record of every post. Issue IDs are permanent. The suggested priority, evidence status, project fit, test result and owner decision are separate fields. All personal decisions start undecided. An item can be reproduced and declined or unreproduced and kept open.

## Source coverage

- **Steam reviews.** Used Valve’s [GetAppReviews](https://partner.steamgames.com/doc/webapi/IUserReviewsService) on 2026-12-13. Requested app `816020` with all languages, both recommendations, all purchase types, no off-topic exclusion, 100 results per page and recent-first cursor pagination until an empty response. Deduplicated on recommendation ID. The newest creation date observed was 2026-12-12. The earliest was 2019-02-14.
- The first-page summary showed **22,492** reviews. Returned unique records totaled **22,490** with 16,494 positive and 5,996 negative recommendations. Rechecking by year and narrower windows left a difference of one record in each of April 2–6 and May 17–21, 2021 UTC. The reason is unknown. No text was invented to fill the gaps. There were 51 blank or whitespace-only bodies among the returned records.
- **Screening.** Searched normalized, whitespace-collapsed public review text with case-insensitive patterns. [Screening aggregates and exact patterns](screening.json) store per-topic counts as `[all matches, negative-recommendation matches, matches created from 2023]`. Year counts are `[all, negative]`. 9,061 distinct reviews matched at least one broad group, including 3,503 negative recommendations. Also inspected targeted game terms, long unmatched negative reviews and counterexamples. Reading was selective. The 29 language tags are platform metadata. Coverage by language varies substantially.
- **Steam discussions.** The [active topic index](https://steamcommunity.com/app/816020/discussions/0/) listed 233 topics over 16 nonempty pages at collection time. Screened their titles and checked the opening posts and available first-page replies of 72 selected threads. Older threads came from targeted search. A thread’s last activity was not treated as a new incident. A link labeled Steam reply cites a specific dated reply on the thread.
- **Verification.** Reviewed Steam’s [game announcements](https://steamcommunity.com/app/816020/allnews/), including the 19 returned by its community announcement feed, alongside publisher notes, Steam support, community examples and published reviews. The final list uses 121 individual Steam reviews with verified public permalinks, 58 Reddit threads, official and project references and other sources. The date on a Steam review is its creation date, not necessarily the date of play. Edits are retained in the catalog metadata where available. Other dates reflect a post, quoted discussion, article, or the inspection date for project and support records. Some are year-only. Linked pages can change, be removed or require sign-in.
- Excluded advertisements, requests for trades and uninformative reactions as evidence of specific bugs. No private groups were accessed. The repository contains summaries and public source links, not raw review dumps, user profiles, saves or game files.

## Priorities and currentness

| Tier | Initial review rule |
| --- | --- |
| P0 | Lead gameplay priorities, save-loss risk and inability to launch or continue. Start with G01 and A01 as requested by the project lead. |
| P1 | Serious control, combat, camera and stability problems where an isolated reproduction would change the next step. |
| P2 | Testable quality-of-life issues, balance questions, difficulty, training and text. |
| P3 | Lower urgency preferences, content, presentation or expansion ideas. |
| P4 | Archive or park. Includes discontinued services, non-target platforms and obsolete claims. This tier does not measure impact on affected players. |

The order is a proposal based on project goals, impact and actionability. No vote totals, keyword frequencies or automated severity scores determined rank. Within each tier similar problems are grouped for efficient retesting. The offline page permits changing the tier and order. It stores review edits by ID only, exports JSON and never patches the game or opens issues.

| Evidence label | Interpretation |
| --- | --- |
| Observed in part | A documented session confirmed part of the report. Read the per-item limit before drawing conclusions. |
| Local data only | Current files or the project’s analysis reveal a relevant condition. This does not demonstrate runtime behavior. |
| Reported since 2023 | At least one relevant report was made from 2023 onward. A retrospective post can describe earlier play. |
| Older, unconfirmed | Older or insufficiently specific evidence. Age alone never proves a fix. |
| Conflicting evidence | Workarounds, counterexamples, device differences or competing accounts need comparison. |
| Changed, retest | A related system or parameter changed. Reproduce on the target build before acting. |
| Historical claim superseded | A specific incident was marked resolved, or the blanket launch-era statement is no longer a safe assumption. This does not rule out local regressions. |
| Service retired | The feature was discontinued. The sales and service dates are different. |
| Preference or design | A request, perceived imbalance or character rule requires a design decision. |
| Other platform | Evidence from another platform must be reproduced independently on Windows 11. |

The six fit recommendations distinguish combat investigation, diagnosis, optional adjustments, later content, outside scope and archive. They do not imply owner approval. No anti-cheat changes, DLC unlockers, redistribution of retail content or online use of the patch are proposed.

## Decisions that depend on dates

- [Steam 1.01](https://steamcommunity.com/games/816020/announcements/detail/1771508274896333997) added a scene skip function and reported loading improvements. [Steam 1.03](https://steamcommunity.com/games/816020/announcements/detail/1812041940027335998) revised the interface again. This addresses H01, but does not resolve the separate end-credit and conditional-skip reports in U04 and U05.
- [February 2019 adjustments](https://en.bandainamcoent.eu/jump-force/news/jump-force-patch-note) altered several characters. [Steam 2.05](https://www.bandainamcoent.com/news/jf-patch-v2-05-ps4-x1-pc) changed Dark End, Perfect Barrier and Red Hawk, among others. Do not assume a change to a roster character also changed a custom avatar’s version.
- [The publisher’s notice](https://en.bandainamcoent.eu/jump-force/news/jump-force-end-of-sales-and-online-service) ends digital sales on February 8, 2022 UTC and specified services on August 25, 2022 UTC, with earlier closure of the Premium Shop. Non-ranked battles, previously purchased DLC and offline play were listed as retained. This is not a 2026 uptime guarantee.
- A [PC technical review](https://primagames.com/featured/jump-force-pc-technical-review) reports manual controller glyph selection. [DSOGaming](https://www.dsogaming.com/articles/jump-force-runs-really-smooth-on-the-pc-but-suffers-from-console-porting-issues/) reports keyboard rebinding and limited mouse camera use. Missing keyboard-specific button hints remain a distinct problem.

## Read-only check on Steam build 8523149

Fifty identifiers in the local `systemtext` tables had nonempty entries in EN, CN, TW and JA. These are labels or descriptions, not proof that an option is enabled, reachable, correctly translated or functioning. Unused and console-specific entries can coexist in these files. No gameplay session was run for this survey.

| Table | IDs checked | What to investigate |
| --- | --- | --- |
| `E-SystemMenu` | 3, 6, 8, 9, 16, 43, 48, 83–87, 95, 100, 101 | Replays, keyboard, camera direction, version mismatch, blur, glyphs and frame-rate options |
| `F-BattleCounter` | 6, 8, 13–15, 29, 49 | Training, CPU, rounds, timers and team presets |
| `P-Pause` | 4, 7, 8, 14, 29, 46 | Training settings, replay save, rematch, scene skip and CPU guard |
| `D-Battle` | 37, 39 | Rematch request and replay handling |
| `R-ETC` | 105, 127, 148, 151, 170 | Retired features, save failures, missing content warnings, restart and update messages |
| `K-TipsInfo` | 9, 19, 27–31, 45, 46 | Shared gauges, throws, escapes, counters and older lobby functions |
| `K-BattleTutorial` | 1013, 1014, 2005, 3007, 3008 | Blocking, movement, escape, tap to switch versus hold for support |
| `P-ActionInfo` | 5 | Guard and smash relationship |

On a supported installation run `python -m unittest discover -s tests -p steam_check.py -k feedback -v` for the [read-only label check](../tests/steam_check.py). [GBC analysis](../docs/GBC.md) and [combat controls](../docs/ROADMAP.md) describe a separate experiment. Asta’s wall and height cases remain hypotheses, not confirmed causes.

## Maintaining this list

Update [catalog.js](catalog.js) without reusing IDs. Keep the original language order in each row. Run `node feedback/render.cjs` for the four Markdown lists and `node --test tests/feedback.test.js` for the integrity checks. Do not commit personal review JSON or the owner’s Excel copy. If someone reports a new problem, retain the reproduction steps, platform, version and date. Update the status only when the evidence changes.
