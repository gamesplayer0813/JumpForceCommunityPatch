# Jump Force Community Patch

[简体中文](README.zh-CN.md) · [Roadmap](docs/ROADMAP.md) · [Developer setup](docs/DEVELOPMENT.md) · [Report a combat issue](https://github.com/gamesplayer0813/JumpForceCommunityPatch/issues/new?template=combat.yml)

An unofficial PC community project to fix reproducible combat problems in **JUMP FORCE**. Fixes come first. New characters come after the current combat issues are resolved and the fixes pass regression testing.

**Project lead** — [gamesplayer0813](https://github.com/gamesplayer0813) sets the priorities and makes gameplay decisions. **OpenAI Codex is currently doing the development work**, including the tooling, tests and documentation. Other AI assistants may contribute in the future.

> **Development stage**
>
> The repository contains a working local toolkit and a bilingual playtest log. No gameplay patch is available yet. Neither issue below has been confirmed fixed in-game.

## What we are fixing first

| Priority | Problem | What a good fix looks like |
| --- | --- | --- |
| 1 | Guard Break Cheese (GBC) | If an earlier blocked attack still locks the defender when a guard break lands, the guard must hold. Ordinary charged breaks still work as soon as the defender is free to act. |
| 2 | Asta’s Black Meteorite | Reproduce whiffs at point-blank range, beside walls and across small height differences. Preserve valid dodges and the move’s normal reach. |
| 3 | Other combat bugs | Reproduce one issue at a time, isolate its cause and keep a regression case for it. |

## Help test

1. Download or clone the repository. Open [playtest/index.html](playtest/index.html) from the downloaded folder in a browser. Keep the adjacent files together. No installation or account is needed.
2. Enter the Steam build, team, stage and existing mods. Begin with `GBC-06` for an ordinary charged break, then try `GBC-01` with a switch. For Asta, start at `AST-07` before testing the wall or a height difference.
3. Record the starting setup in **A**. Leave **B** empty until a candidate patch exists. Mark uncertain timing as **Unclear**. Save the JSON to resume later, or export a Markdown report and review it before sharing.

The log is local and manual. It records only what you enter. [How to collect useful evidence](docs/ROADMAP.md#first-playtest).

## Set up development

On Windows x64 with Python 3.11+ and .NET Desktop Runtime 8 x64, run these commands in the repository root.

```powershell
python -m jfcp setup
python -m jfcp doctor
python -m jfcp survey
python -m jfcp probe
python -m jfcp snapshot
```

Setup finds the Steam installation, verifies portable tool downloads and tests V4 packaging using synthetic data. The snapshot reads the entire installation once. A later `python -m jfcp verify` detects changed, missing or added files.

All work stays in the ignored `.local/` directory. The toolkit does not launch the game, alter its files or interact with anti-cheat. See [installation, commands and limits](docs/DEVELOPMENT.md) for alternate paths, compatibility and test instructions.

## Credit and reuse

You can use, modify, redistribute and sell this project’s original work, including in closed-source projects. When sharing it or a work incorporating it, **credit gamesplayer0813 in the credits, description page or README**. One suitable line is

> Jump Force Community Patch by gamesplayer0813

See the [custom attribution license](LICENSE). The credit requirement applies to the project author. No separate AI credit is required. Game assets, trademarks and third-party tools remain with their respective owners. This project is unaffiliated with the game’s creators or publishers.
