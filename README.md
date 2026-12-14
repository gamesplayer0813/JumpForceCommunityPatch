# Jump Force Community Patch

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

[Quick menu](docs/MENU.md) · [Community feedback](feedback/README.md) · [Roadmap](docs/ROADMAP.md) · [Developer setup](docs/DEVELOPMENT.md) · [Languages](docs/LANGUAGES.md) · [Report an issue](https://github.com/gamesplayer0813/JumpForceCommunityPatch/issues/new?template=combat.yml)

> **Windows 11 x64 · Steam only · Existing game required**
>
> You must already own and install **JUMP FORCE on Steam**. We do not provide the game, any game files, DLC, or a DLC character unlocker. DLC characters require your own Steam entitlements.

This unofficial community project tackles reproducible combat problems in **JUMP FORCE**, starting with Guard Break Cheese. New characters come after the current combat issues are resolved and the fixes pass regression testing.

**Project lead** — [gamesplayer0813](https://github.com/gamesplayer0813) sets the priorities and makes gameplay decisions. **OpenAI Codex is currently doing the development work**, including the tooling, tests and documentation. Other AI assistants may contribute in the future.

> **Steam 3.02 · build `8523149`**. The on-device offline session reached the game and loaded the changes with an existing alternate launcher. Compatibility with a clean stock launcher is unverified. Keep the console open until cleanup finishes. Never put a generated PAK in the game by hand.

## Quick menu and CAC profiles

After [setup](docs/MENU.md), open [Launch-JFCP.cmd](Launch-JFCP.cmd). Choose **Offline battle**, tick the GBC experiment and start. Pick your avatar as usual. Once story progress permits, the chosen counter opens without walking. **Quick menu** opens the in-game hub menu instead. **Online battle** launches through Steam without a JFCP session.

The menu hides the hub during its own dialogs. The 3D map still loads. Missions, shop, upgrades and J-Skills use the game’s own screens. Save and switch paired or separate CAC movesets and looks in the launcher. Applying them in the game and switching live avatars still need native support.

[Opening shortcut](docs/MENU.md) · `python -m jfcp intro status` · `python -m jfcp intro restore`

**Fixed practice matches** are available under **Offline battle → Offline mode**. Compare switches and assists in a 3v1 GBC drill or test Asta’s tracking in a 1v1. Run A and B in separate sessions. **Prepare A/B log** verifies both builds and creates a blank log without starting the game. [Practice guide](docs/MENU.md#practice). Both new setups still need in-game verification.

[Automated GBC tests](docs/BATTLE.md) · Run [Check-GBC.cmd](Check-GBC.cmd) for six local simulations without starting the game. [Arm-GBC.cmd](Arm-GBC.cmd) tries a live pressure test after you enter the offline lobby and lock Windows. No live match has yet been verified from a locked start.

## What we are fixing first

| Priority | Problem | What a good fix looks like |
| --- | --- | --- |
| 1 | Guard Break Cheese (GBC) | If an earlier blocked attack still locks the defender when a guard break lands, the guard must hold. Ordinary charged breaks still work as soon as the defender is free to act. |
| 2 | Asta’s Black Meteorite | Reproduce whiffs at point-blank range, beside walls and across small height differences. Preserve valid dodges and the move’s normal reach. |
| 3 | Other combat bugs | Reproduce one issue at a time, isolate its cause and keep a regression case for it. |

## Languages

The toolkit and [offline log](playtest/index.html) support English, Simplified Chinese, Traditional Chinese and Japanese. Use the log’s language selector or run `python -m jfcp --lang ja doctor` for Japanese tool output. Other choices are `en`, `zh-CN` and `zh-TW`.

Steam offers English and both Chinese variants. To try Japanese menus and subtitles, set the game to **English** in Steam, then choose **日本語** in the launch dialog. Japanese menus were observed in game. Some labels remain in English and full story coverage is unverified. No voice settings change. [Language notes](docs/LANGUAGES.md).

## Help test

Start with the [prioritized complaints and requests](feedback/README.md). Each entry has evidence, an assessment and a next check. Open [feedback/index.html](feedback/index.html) locally to filter, reorder and save private decisions. Reports are leads for testing. Inclusion does not commit the project to a change.

1. Download or clone the repository. Open [playtest/index.html](playtest/index.html) from the downloaded folder in a browser. Keep the adjacent files together. The log runs offline without additional software.
2. Enter the Steam build, team, stage and existing mods. Begin with `GBC-06` for an ordinary charged break, then try `GBC-01` with a switch. For Asta, start at `AST-07` before testing the wall or a height difference.
3. Record the starting setup in **A**. Use **B** only for a separately identified candidate. Mark uncertain timing as **Unclear**. Save the JSON to resume later, or export a Markdown report and review it before sharing.

The log is local and manual. It records only what you enter. [How to collect useful evidence](docs/ROADMAP.md#first-playtest).

## Set up development

On Windows 11 x64 with Python 3.11+ and .NET Desktop Runtime 8 x64, run these commands in the repository root.

```powershell
python -m pip install -r requirements-menu.txt
python -m jfcp setup
python -m jfcp doctor
python -m jfcp survey
python -m jfcp probe
python -m jfcp snapshot
python -m jfcp gbc inspect
python -m jfcp gbc charge
python -m jfcp offline build --guard
```

Setup finds the Steam installation, verifies portable tool downloads and tests V4 packaging using synthetic data. The snapshot reads the entire installation once. A later `python -m jfcp verify` detects changed, missing or added files.

`python -m jfcp gbc charge` checks the release windows. Use `python -m jfcp offline build --guard` to build privately, or `python -m jfcp offline play --start offline --guard` to play one offline session. [GBC test notes](docs/GBC.md).

**One controlled test passed.** Against a guarding CPU, a neutral MAX broke guard, a MAX immediately after a blocked opener did not, and delaying the MAX allowed the break again. The test forced the timings. Switches, assists and the first actionable frame still need human-input checks. Leave Asta tracking off for GBC comparisons. All generated archives are private.

## Credit and reuse

You can use, modify, redistribute and sell this project’s original work, including in closed-source projects. When sharing it or a work incorporating it, **credit gamesplayer0813 in the credits, description page or README**. One suitable line is

> Jump Force Community Patch by gamesplayer0813

See the [custom attribution license](LICENSE). The credit requirement applies to the project author. No separate AI credit is required. Game assets, trademarks and third-party tools remain with their respective owners. This project is unaffiliated with the game’s creators or publishers.
