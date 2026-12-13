# Quick menu and avatar profiles

[English](MENU.md) · [简体中文](MENU.zh-CN.md) · [繁體中文](MENU.zh-TW.md) · [日本語](MENU.ja.md)

[Home](../README.md) · [Combat roadmap](ROADMAP.md) · [Languages](LANGUAGES.md)

**Local experiment for Windows 11 x64, Steam build `8523149`.** You must already own and install JUMP FORCE. No game files, DLC or character unlockers are supplied. Back up your saves before playtesting. Keep generated packages private.

[Launch-JFCP.cmd](../Launch-JFCP.cmd) opens a local home screen before Steam starts. Pick a destination or organize custom avatar (CAC) profiles. The in-game part is a separate Lua experiment. It asks the game to open a counter when the normal lobby becomes ready. The title screen, avatar selection, progress checks and underlying lobby still load. **No live game session or matchmaking has been verified.**

## First run

Use standard x64 CPython 3.11–3.14. Run this from the checkout. A configured checkout only needs the menu dependency and launcher.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-menu.txt
.\.venv\Scripts\python.exe -m jfcp setup
.\.venv\Scripts\python.exe -m jfcp menu inspect
.\Launch-JFCP.cmd
```

You can also run `.\.venv\Scripts\python.exe -m jfcp --lang en menu play`. Leave the console open. Only the local browser tab receives the session link. Use the top-right close button to stop the service. It also exits after two idle hours. Opening [index.html](../menu/index.html) directly shows a preview with no access to game data.

- Use arrow keys or the D-pad to select a destination. Enter or A opens a confirmation. Esc or B cancels. The standard gamepad shortcuts operate only while the launcher has focus.
- **Play via Steam** verifies the installation and installs the selected experimental package before asking [Steam](https://partner.steamgames.com/doc/api/ISteamApps) to launch app `816020`. The route stays installed for future starts. The game must be closed when changing packages. Remove GBC, its load check and other mods first. Leave the launcher and anti-cheat configuration alone.
- The launcher's language changes local labels and catalog names. For the game itself, use [text settings](LANGUAGES.md). Test only English, Simplified Chinese, Traditional Chinese or Japanese. Voice settings stay unchanged.
- **Remove menu patch** removes the matching recorded package only. Profiles survive removal. The CLI works even if the game cannot reach the menu. Keep `.local/` until you have rolled back.

## Destinations

| First screen | Expected behavior after initialization |
| --- | --- |
| Offline battle | The original counter offers CPU, local versus, spectator, training and team presets. |
| Online battle | The original progress and sign-in checks run before the player or quick match counter. A failed sign-in must return safely. Do not join live matches with experimental builds. |
| In-game menu | A three-button dialog offers offline, online and More. More cycles through missions and story, shop and upgrades, then avatar settings, J-Skill viewer and Home. |
| Missions / Continue story | Use the original mission flow. When the observed main objective is a mission desk, Story opens missions. Otherwise it releases control to the scene. An unknown objective also falls back to the scene. |
| Shop / Upgrades / J-Skill viewer | Open the corresponding original counter. The game handles inventory, costs and progress. |
| Avatar & system | Releases control for the game's own customization and system menu. Open it with the usual menu button. |

The shortcut coroutine waits through the prologue and scene transitions without taking input. A scene that interrupts a dialog discards the pending choice. Cancel goes up one page. Cancel on the first page gives control back to the game. Interact with the first offline desk to reopen the menu. The private build cache is keyed by package hash. Known previous installs can be removed or upgraded using their matching receipts.

The [publisher's service notice](https://en.bandainamcoent.eu/jump-force/news/jump-force-end-of-sales-and-online-service) retired the online lobby and ranked play. The two remaining entries reflect the installed counter table. Availability today still needs confirmation.

## Save and switch profiles

1. Select **Add profile** and record the number and name of an existing avatar. The launcher does not discover your save slots. It has six local slots. Each has separate movesets and looks.
2. Set three abilities and one awakened ability, optional modifiers and J-Skills. Save the appearance separately. Search by name or ID. Use notes for colors and details that do not have editable fields. Missing names show a numeric ID.
3. Select a saved preset or use **Save as new** with a fresh name. LB/RB switch profiles. X cycles movesets and Y cycles looks. Supported browsers offer a floating preset picker. Check it in windowed mode. Exclusive fullscreen can cover it.
4. Changes persist in `.local/avatars.sqlite3` with one undo step. Another tab must reload if its revision is stale. Close the launcher before backing up that file.

**These choices update the local reference only.** Switching the live CAC, capturing equipped items and applying a build without returning to the title remain open work. The catalog checks avatar-eligible moves, the awakened slot and known appearance conflicts. It cannot establish ownership, body compatibility or every skill restriction. The tool never writes `JFSaveData.dat`. Do not use story equipment grants to replace an inventory-aware editor.

## Build, test and undo

Each line is independent. `build` makes a private artifact only. `install` also deploys it. Omit `--start` for `home`. Other routes are `offline`, `online`, `missions`, `story`, `shop`, `upgrade`, `avatar` and `viewer`. `verify` needs a pre-install snapshot.

```powershell
.\.venv\Scripts\python.exe -m jfcp menu build --start offline
.\.venv\Scripts\python.exe -m jfcp menu install --start home
.\.venv\Scripts\python.exe -m jfcp menu remove
.\.venv\Scripts\python.exe -m jfcp verify
```

The builder validates the Steam executable and archive, all relevant records and the original desk. It keeps the original desk registration and adds [our Lua menu](../jfcp/menu.lua) to desk 11001. An unassigned test NPC script (9004) is made inert in the private copy to keep the export length unchanged. Four localized exports share identical UTF-16 suffixes. Each retains all 6,843 messages and adds 19. Only five exports enter the package. Every route has [pinned hashes](../jfcp/menu_checksums.json). No originals are replaced.

Run `.\.venv\Scripts\python.exe -m unittest discover -s tests -p steam_check.py -v` for read-back, disposable installation, rollback and coroutine tests. The harness uses local, digest-checked Lua callbacks and simulated UI and login responses. It never starts Steam or a match.

Use the [menu test log](../playtest/index.html#NAV-01) for ten navigation checks and four avatar checks. It keeps a separate session from the combat log. Leave CAC-03 and CAC-04 blank until a native implementation is available. Never infer a game result from a launcher click.

For the first live test, record the unmodified startup, close the game, then install `home` and select an avatar past the prologue. Confirm that the dialog appears without walking. Test cancel, reopen at the first offline desk, play training twice, and check input recovery. Test missions and results, a story target, shop cancellation, upgrades without spending, and the normal editor. A new save or ongoing scene must retain control. If a dialog fails to load, input sticks or the wrong slot appears, stop, exit and remove the menu patch. Record build, language, route and actual outcome. Do not upload the save, package or private catalog.
