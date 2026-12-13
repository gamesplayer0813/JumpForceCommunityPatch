# Quick menu and avatar profiles

[English](MENU.md) · [简体中文](MENU.zh-CN.md) · [繁體中文](MENU.zh-TW.md) · [日本語](MENU.ja.md)

[Home](../README.md) · [Combat roadmap](ROADMAP.md) · [Languages](LANGUAGES.md)

**Local experiment for Windows 11 x64, Steam build `8523149`.** You must already own and install JUMP FORCE. No game files, DLC or character unlockers are supplied. Back up your saves before playtesting. Keep generated packages private.

> **Steam 3.02 runtime result** — An unsigned menu PAK crashed the client before Lua ran. Loose files left the normal title and 3D lobby unchanged. The toolkit blocks unsigned installs, including GBC and the pose diagnostic. Do not copy generated PAKs into your game. If you installed an older experiment, close the game and run its matching `python -m jfcp menu remove` or `python -m jfcp gbc remove` command.

The local launcher starts app 816020 via Steam. The nine destinations show mode information only. You still select a slot and navigate inside the game. In the verified 3.02 startup sequence a left click skipped the opening movie, then Start opened six avatar slots. Two existing slots reached different lobby locations. No matchmaking was attempted.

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

- Use arrow keys or the D-pad to select a destination. Enter or A opens a confirmation. Esc or B cancels. The standard gamepad shortcuts operate only while the launcher has focus.
- Use **Back up save** or `python -m jfcp menu backup` after the save icon disappears. This copies the last on-disk `JFSaveData.dat` for all slots into `.local/save-backups/<sha256>/`. The same content is stored once. A copy taken in the lobby matched the save after exit. This cannot capture unsaved changes, force a save or restore an individual character. Keep the copies private.
- The launcher's language changes local labels and catalog names. For the game itself, use [text settings](LANGUAGES.md). Test only English, Simplified Chinese, Traditional Chinese or Japanese. Voice settings stay unchanged.
- **Game text** compares matching entries in all four installed text tables by name and ID. Use a short phrase from a menu or subtitle. Story matches can contain spoilers.
- **Remove menu patch** removes the matching recorded package only. Profiles survive removal. The CLI works even if the game cannot reach the menu. Keep `.local/` until you have rolled back.

## Opening shortcut

Close the game and select **Opening → Shorten opening**. JFCP verifies the loose title movie and keeps the original beside it as `TitleMovie.mp4.jfcp-original`. A locally generated 0.4-second silent black clip takes the place of the 153.5-second opening until you select **Restore opening**. Logos, title, avatar selection and the hub remain. No PAK, story movie or voice file changes. Restore before verifying the Steam files. If interrupted, keep the backup and use `python -m jfcp intro restore`. A mismatched file stops the operation.

We reached the original 3.02 title without input on five launches, verified the original video after each exit and saw the previous avatar selection on the next launch. The test harness restored the video after each run. The launcher option persists until you restore it.

## Destinations

The guide cards cover offline, online, startup, missions, story, shop, upgrades, avatar settings and the J-Skill viewer. The rows below describe the **intended Lua behavior**. Only isolated simulations reached those callbacks.

| First screen | Expected behavior after initialization |
| --- | --- |
| Offline battle | The original counter offers CPU, local versus, spectator, training and team presets. |
| Online battle | The original progress and sign-in checks run before the player or quick match counter. A failed sign-in must return safely. Do not join live matches with experimental builds. |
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

`menu build` and `gbc build` are for local analysis only. `--start` selects the first requested action in the simulated menu. Test only in private fixture directories. Existing install receipts remain removable.

```powershell
.\.venv\Scripts\python.exe -m jfcp menu build --start offline
.\.venv\Scripts\python.exe -m jfcp menu backup
.\.venv\Scripts\python.exe -m jfcp menu remove
.\.venv\Scripts\python.exe -m jfcp verify
```

The [builder](../jfcp/menu.py) verifies the Steam build, all five original resources and the compiled route. The private experiment retains the callbacks of desk 11001, reuses the unassigned test slot 9004, and adds 19 labels to each of four languages while retaining all 6,843 prior messages. [Route checksums](../jfcp/menu_checksums.json) verify reproducibility only. The real client rejected the unsigned PAK before it could execute the menu. A separate six-file loose export trial showed neither the selection marker nor the menu. Removal restored the original startup.

Run `.\.venv\Scripts\python.exe -m unittest discover -s tests -p steam_check.py -v` for read-back, disposable installation, rollback and coroutine tests. The harness uses local, digest-checked Lua callbacks and simulated UI and login responses. It never starts Steam or a match.

Use the [menu test log](../playtest/index.html#NAV-01) for ten navigation checks and four avatar checks. It keeps a separate session from the combat log. Leave CAC-03 and CAC-04 blank until a native implementation is available. Never infer a game result from a launcher click.
