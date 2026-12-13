# Jump Force Community Patch

[English](README.md) · [简体中文](README.zh-CN.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

[Quick menu](docs/MENU.md) · [Community feedback](feedback/README.md) · [Roadmap](docs/ROADMAP.md) · [Developer setup](docs/DEVELOPMENT.md) · [Languages](docs/LANGUAGES.md) · [Report an issue](https://github.com/gamesplayer0813/JumpForceCommunityPatch/issues/new?template=combat.yml)

> **Windows 11 x64 · Steam only · Existing game required**
>
> You must already own and install **JUMP FORCE on Steam**. We do not provide the game, any game files, DLC, or a DLC character unlocker. DLC characters require your own Steam entitlements.

This unofficial community project tackles reproducible combat problems in **JUMP FORCE**, starting with Guard Break Cheese. New characters come after the current combat issues are resolved and the fixes pass regression testing.

**Project lead** — [gamesplayer0813](https://github.com/gamesplayer0813) sets the priorities and makes gameplay decisions. **OpenAI Codex is currently doing the development work**, including the tooling, tests and documentation. Other AI assistants may contribute in the future.

> **Phase 1 · Experimental GBC candidate**
>
> The shared guard-break routes have been located on Steam build `8523149`. The [local builder and test plan](docs/GBC.md) are ready. Package read-back and rollback passed. The in-game effect and the first actionable frame still need confirmation. No release is available.

## Quick menu and CAC profiles

Open [Launch-JFCP.cmd](Launch-JFCP.cmd) after [setting up the menu](docs/MENU.md). Choose offline or online play, story, missions, shop, upgrades, the J-Skill viewer or the original customization flow. Save and switch per-avatar movesets and looks locally. The game still loads its title and lobby logic. Live avatar switching and automatic equipment changes are pending. Test the menu and GBC separately.

## What we are fixing first

| Priority | Problem | What a good fix looks like |
| --- | --- | --- |
| 1 | Guard Break Cheese (GBC) | If an earlier blocked attack still locks the defender when a guard break lands, the guard must hold. Ordinary charged breaks still work as soon as the defender is free to act. |
| 2 | Asta’s Black Meteorite | Reproduce whiffs at point-blank range, beside walls and across small height differences. Preserve valid dodges and the move’s normal reach. |
| 3 | Other combat bugs | Reproduce one issue at a time, isolate its cause and keep a regression case for it. |

## Languages

The toolkit and [offline log](playtest/index.html) support English, Simplified Chinese, Traditional Chinese and Japanese. Use the log’s language selector or run `python -m jfcp --lang ja doctor` for Japanese tool output. Other choices are `en`, `zh-CN` and `zh-TW`.

Game menus and subtitles have a separate experimental setting. Run `python -m jfcp text audit` to check the installed text tables, then `python -m jfcp text preview ja` to preview a Japanese setting. With the game closed, `python -m jfcp text set ja` requests Japanese text and `python -m jfcp text restore` undoes the change. The tool does not edit voice settings. Steam may override this preference. Japanese text is present locally but is not listed as a supported Steam interface. [Read the limitations and testing steps](docs/LANGUAGES.md).

## Help test

Start with the [prioritized complaints and requests](feedback/README.md). Each entry has evidence, an assessment and a next check. Open [feedback/index.html](feedback/index.html) locally to filter, reorder and save private decisions. Reports are leads for testing. Inclusion does not commit the project to a change.

1. Download or clone the repository. Open [playtest/index.html](playtest/index.html) from the downloaded folder in a browser. Keep the adjacent files together. The log runs offline without additional software.
2. Enter the Steam build, team, stage and existing mods. Begin with `GBC-06` for an ordinary charged break, then try `GBC-01` with a switch. For Asta, start at `AST-07` before testing the wall or a height difference.
3. Record the starting setup in **A**. Use **B** only for a separately identified candidate. Mark uncertain timing as **Unclear**. Save the JSON to resume later, or export a Markdown report and review it before sharing.

The log is local and manual. It records only what you enter. [How to collect useful evidence](docs/ROADMAP.md#first-playtest).

## Set up development

On Windows 11 x64 with Python 3.11+ and .NET Desktop Runtime 8 x64, run these commands in the repository root.

```powershell
python -m jfcp setup
python -m jfcp doctor
python -m jfcp survey
python -m jfcp probe
python -m jfcp snapshot
python -m jfcp gbc inspect
python -m jfcp gbc build
```

Setup finds the Steam installation, verifies portable tool downloads and tests V4 packaging using synthetic data. The snapshot reads the entire installation once. A later `python -m jfcp verify` detects changed, missing or added files.

These commands leave the installation alone. The GBC builder reads the matching installed game and writes a **private, local-only** archive under `.local/builds/`. Never upload that archive. The `gbc install` and `gbc remove` commands manage the GBC test package. GBC commands leave the game closed. The separate menu launcher requests a Steam start after confirmation. The tools leave the original files and anti-cheat configuration alone. See [developer setup](docs/DEVELOPMENT.md) and the [GBC experiment](docs/GBC.md).

## Credit and reuse

You can use, modify, redistribute and sell this project’s original work, including in closed-source projects. When sharing it or a work incorporating it, **credit gamesplayer0813 in the credits, description page or README**. One suitable line is

> Jump Force Community Patch by gamesplayer0813

See the [custom attribution license](LICENSE). The credit requirement applies to the project author. No separate AI credit is required. Game assets, trademarks and third-party tools remain with their respective owners. This project is unaffiliated with the game’s creators or publishers.
