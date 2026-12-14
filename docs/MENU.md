# Quick menu and avatar profiles

[English](MENU.md) · [简体中文](MENU.zh-CN.md) · [繁體中文](MENU.zh-TW.md) · [日本語](MENU.ja.md)

[Home](../README.md) · [Combat roadmap](ROADMAP.md) · [Languages](LANGUAGES.md)

**Local experiment for Windows 11 x64, Steam build `8523149`.** You must already own and install JUMP FORCE. No game files, DLC or character unlockers are supplied. Back up your saves before playtesting. Keep generated packages private.

> **Steam 3.02 · build `8523149`**. The on-device offline session reached the game and loaded the changes with an existing alternate launcher. Compatibility with a clean stock launcher is unverified. Keep the console open until cleanup finishes. Never put a generated PAK in the game by hand.

Open **Launch-JFCP.cmd**, select a destination and confirm. The game still handles the title, avatar choice and autosave. Once the lobby is active and the story permits it, JFCP opens your chosen counter or the quick menu. The menu covers the 3D view during its own dialogs. The map still loads and may appear briefly. Cancel on the first page to return to normal movement.

## First run

Use standard x64 CPython 3.11–3.14. Run this from the checkout. A configured checkout only needs the menu dependency and launcher.

The following setup includes the optional opening encoder. Omit its install line if you only need profiles and backups.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-menu.txt
.\.venv\Scripts\python.exe -m pip install -r requirements-intro.txt
.\.venv\Scripts\python.exe -m jfcp setup
.\.venv\Scripts\python.exe -m jfcp menu inspect
.\Launch-JFCP.cmd
```

You can also run `.\.venv\Scripts\python.exe -m jfcp --lang en menu play`. Leave the console open. Only the local browser tab receives the session link. Use the top-right close button to stop the service. It also exits after two idle hours. Opening [index.html](../menu/index.html) directly shows a preview with no access to game data.

- Arrows or D-pad select a destination. Enter or A opens the dialog. Use up/down to focus an option, left/right to change the language, A to toggle a checkbox or press the focused button, and Esc or B to cancel. Gamepad controls require launcher focus.
- Use **Back up save** or `python -m jfcp menu backup` after the save icon disappears. This copies the last on-disk `JFSaveData.dat` for all slots into `.local/save-backups/<sha256>/`. The same content is stored once. A copy taken in the lobby matched the save after exit. This cannot capture unsaved changes, force a save or restore an individual character. Keep the copies private.
- The launcher's language changes local labels and catalog names. For the game itself, use [text settings](LANGUAGES.md). Test only English, Simplified Chinese, Traditional Chinese or Japanese. Voice settings stay unchanged.
- **Game text** compares matching entries in all four installed text tables by name and ID. Use a short phrase from a menu or subtitle. Story matches can contain spoilers.
- The Steam launch starts after the game build, local data, private package and save backup pass their checks. Combat options are off by default. Keep the console open. When JUMP FORCE closes, wait for the launcher to report cleanup before starting the original game.

<a id="practice"></a>
## Matched A/B practice

**Both new match setups need live testing.** Local checks cover the data, four languages, installed Lua callbacks and isolated rollback. Both sides use New York, one 150-second round and zero EXP and gold rewards. You control the moves and record what happens.

1. Choose **Offline battle → Play offline** and select an **Offline mode** in the confirmation window. The default battle counter keeps normal team selection. Fixed drills ignore the counter’s combat checkboxes.
2. Optionally select **Prepare A/B log**. This verifies the setup, scripts and combat differences in both packages without launching Steam, installing a mod or reading saves. Save your existing log first. In the [playtest log](../playtest/index.html), choose **Combat → Import** and open the generated `.local/reports/jfcp-session-…json`. It contains the settings and both checksums. Observations start empty.
3. Launch A, pick your avatar as usual and check the group shown before choosing **Start practice**. Confirm again for a rematch or cancel to return to the lobby. If the prompt is missing, check installation and story progress. Exclude ordinary matches. Quit the game and let cleanup finish before starting B with the same language, facing and spacing.
4. Save your results as JSON. Build details stay in separate local files such as `.local/reports/gbc-lab-A.json` and `gbc-lab-B.json`. Only import the log whose filename starts with `jfcp-session-`.

| Drill | What to try |
| --- | --- |
| GBC | Goku, Piccolo and Gaara face a guarding Vegeta. A uses stock guard rules. B enables only GBC. Try a standalone MAX, then switch after a blocked Kamehameha. Separately try a support attack without switching. The default prompt uses a tap of L2 for a switch and a hold for support. See [timing and counterexamples](GBC.md#practice). |
| Asta | Vegeta is set to idle. A uses stock tracking. B enables only the tracking experiment. Both request one opening Awakening Gauge fill for the player. Check the gauge first. Try Black Meteorite at mid-range (AST-07), then repeat up close and beside a wall in separate bouts. If the gauge stays empty, use stock training settings. Exclude attempts where the move never started. An idle CPU cannot validate dodges. |


## Opening shortcut

Close the game and select **Opening → Shorten opening**. JFCP verifies the loose title movie and keeps the original beside it as `TitleMovie.mp4.jfcp-original`. A locally generated 0.4-second silent black clip takes the place of the 153.5-second opening until you select **Restore opening**. Logos, title, avatar selection and the hub remain. No PAK, story movie or voice file changes. Restore before verifying the Steam files. If interrupted, keep the backup and use `python -m jfcp intro restore`. A mismatched file stops the operation.

The checkbox in the launch dialog shortens just this session and restores the original on exit. If the opening was already short, the session keeps that preference. The separate **Opening** button changes the preference until you restore it.

## Destinations

Tested on a progressed save. The offline counter, training rules, missions, shop, upgrades and J-Skill viewer opened without walking. Returning to menu pages was also observed. No purchases, upgrades, online matches or story completion were tested. The script waits for a free lobby with story value 9000 at least 103 and flag 9010 clear. It never sets those flags.

| First screen | Expected behavior after initialization |
| --- | --- |
| Offline battle | The original counter offers CPU, local versus, spectator, training and team presets. |
| Online battle | The launcher starts the game without temporary JFCP files. The offline quick menu explains how to restart. Never enter online play from another counter while testing. |
| In-game menu | A three-button dialog offers offline, online and More. More cycles through missions and story, shop and upgrades, then avatar settings, J-Skill viewer and Home. |
| Missions / Continue story | Use the original mission flow. When the observed main objective is a mission desk, Story opens missions. Otherwise it releases control to the scene. An unknown objective also falls back to the scene. |
| Shop / Upgrades / J-Skill viewer | Open the corresponding original counter. The game handles inventory, costs and progress. |
| Avatar & system | Releases control for the game's own customization and system menu. Open it with the usual menu button. |

The [publisher's service notice](https://en.bandainamcoent.eu/jump-force/news/jump-force-end-of-sales-and-online-service) retired the online lobby and ranked play. The two remaining entries reflect the installed counter table. Availability today still needs confirmation.

## Save and switch profiles

1. Select **Add profile** and record the number and name of an existing avatar. The launcher does not discover your save slots. It has six local slots. Each has separate movesets and looks.
2. Set three abilities and one awakened ability, optional modifiers and J-Skills. Save the appearance separately. Search by name or ID. Use notes for colors and details that do not have editable fields. Missing names show a numeric ID.
3. Select saved presets independently, or rename one and choose **Save as new**. Once this profile has both a moveset and a look, **Pair moves and look** lets you name a combination. Select it on the main or floating panel to switch both parts in one step. Exclusive fullscreen can hide the panel.
4. With the launcher focused, LB/RB switch profiles, X cycles movesets, Y cycles looks and LT/RT cycle saved loadouts. A combination you have not named still keeps your two individual choices.
5. Editing a preset updates every loadout that uses it in the same profile. Removing a loadout keeps both presets. Removing an individual preset lists any linked loadouts that will be removed with it before confirmation.
6. Changes persist in `.local/avatars.sqlite3` with one undo step. Another tab must reload if its revision is stale. Close the launcher before backing up that file.

**These choices update the local reference only.** Switching the live CAC, capturing equipped items and applying a build without returning to the title remain open work. The catalog checks avatar-eligible moves, the awakened slot and known appearance conflicts. It cannot establish ownership, body compatibility or every skill restriction. The tool never writes `JFSaveData.dat`. Do not use story equipment grants to replace an inventory-aware editor.

## Research builds and removal

Close the game first. If the console was interrupted, use **Restore session** or `python -m jfcp offline restore`. The tool refuses to remove unrecognized, replaced or extra files. Keep `.local/offline-session.json` and check the warning. A second process cannot remove a live session. `menu remove` and `gbc remove` apply only to older receipts. `menu build` produces a historical research package. Do not install it manually.

```powershell
.\.venv\Scripts\python.exe -m jfcp menu backup
.\.venv\Scripts\python.exe -m jfcp offline build --start home --guard
.\.venv\Scripts\python.exe -m jfcp offline play --start offline --guard
.\.venv\Scripts\python.exe -m jfcp offline status
.\.venv\Scripts\python.exe -m jfcp verify
```

Steam 3.02 rejected a loose, unsigned PAK before Lua ran. Loose exports did not take effect. A temporary pair in `~mods/JFCP_Session/` loaded on the tested installation. The [session manager](../jfcp/offline_session.py) follows the [Unverum companion layout](https://github.com/TekkaGB/Unverum/blob/master/Unverum/ModLoader.cs#L87-L110). It copies a verified `.sig` from this installation unchanged. This does not sign the new PAK. No launcher, keys, executable patches or anti-cheat changes are provided. Keep both files private.

Each session compiles the reviewed menu from [its Lua source](../jfcp/menu.lua). It retains the original desk registration, uses the unassigned test slot and adds 19 labels. Keep the background visible on the original counters. Holding the fade across training hid the character models in a separate test.

Run `.\.venv\Scripts\python.exe -m unittest discover -s tests -p steam_check.py -v` for read-back, disposable installation, rollback and coroutine tests. The harness uses local, digest-checked Lua callbacks and simulated UI and login responses. It never starts Steam or a match.

Use the [menu test log](../playtest/index.html#NAV-01) for ten navigation checks and four avatar checks. It keeps a separate session from the combat log. Leave CAC-03 and CAC-04 blank until a native implementation is available. Never infer a game result from a launcher click.
