# Developer setup

[English](DEVELOPMENT.md) · [简体中文](DEVELOPMENT.zh-CN.md) · [繁體中文](DEVELOPMENT.zh-TW.md) · [日本語](DEVELOPMENT.ja.md)

[Home](../README.md) · [Test plan](ROADMAP.md)

> **Steam 3.02 runtime result** — An unsigned menu PAK crashed the client before Lua ran. Loose files left the normal title and 3D lobby unchanged. The toolkit blocks unsigned installs, including GBC and the pose diagnostic. Do not copy generated PAKs into your game. If you installed an older experiment, close the game and run its matching `python -m jfcp menu remove` or `python -m jfcp gbc remove` command.

## Windows 11 x64

Only the Windows 11 x64 Steam version of **JUMP FORCE** is supported. You must already own and install it through Steam. This project provides no game files, DLC, or DLC character unlocker. Your Steam account must own any DLC you use.

Use Git and Python 3.11 or later. The Python toolkit uses only the standard library. UAssetGUI also needs [.NET Desktop Runtime 8 x64](https://dotnet.microsoft.com/en-us/download/dotnet/8.0). The playtest page runs without Python or Node.js.

```powershell
git clone https://github.com/gamesplayer0813/JumpForceCommunityPatch.git
Set-Location JumpForceCommunityPatch
python -m jfcp setup
python -m jfcp doctor
python -m jfcp probe
python -m jfcp snapshot
```

If Steam discovery is ambiguous, run `python -m jfcp setup --game "D:\SteamLibrary\steamapps\common\JUMP FORCE"` with the actual folder containing `JUMP_FORCE` and `Engine`. Keep the checkout outside that folder. The selected path is stored only in `.local/config.json`. Run setup with a new explicit path to change it.

Setup downloads [repak 0.2.3](https://github.com/trumank/repak/releases/tag/v0.2.3) and [UAssetGUI 1.1.0](https://github.com/atenfyr/UAssetGUI/releases/tag/v1.1.0) into `.local/tools/`. Release SHA-256 values and executable hashes are pinned in [toolchain.py](../jfcp/toolchain.py) and checked before use. No global installer or PATH changes are needed. Re-running setup reuses verified binaries. To update a tool, review the upstream release and hashes and rerun the tests before changing the pins.

## Languages and Windows support

Use `--lang en`, `--lang zh-CN`, `--lang zh-TW` or `--lang ja` for the toolkit. [In-game text preferences](LANGUAGES.md) are independent. The CLI checks the Windows 11 x64 client before any operation. Windows 10, Windows Server and other systems are unsupported. CI runners only test isolated components and the platform gate. The offline log and documentation remain readable without a game installation.

## Commands

Read-only inspection, local research builds and removal of previously recorded experiments. Installation is blocked on the signed Steam build.

| Command | Purpose |
| --- | --- |
| `setup [--game PATH]` | Check the Steam layout, fetch the two portable tools, run a synthetic packaging test and save the game path. |
| `doctor` | Verify the tool hashes, report the Steam build, check six V4 footers and look for corresponding nonempty .sig files. Report extra PAKs and a known alternate-launcher layout. This is not signature verification. |
| `tools` | Install or repair just the pinned tools. No game needed. |
| `smoke` | Create a temporary V4 package and read it back. No game needed. |
| `survey [--exports]` | Classify loose assets under the game’s Content folder or `.local/exports/`. Write a private inventory to `.local/reports/`. |
| `probe [--all]` | Export and rebuild a copy of one loose media asset or all loose media assets. Compare SHA-256 and record results under `.local/reports/`. |
| `snapshot [name]` | Read every file under the game root and save relative paths and SHA-256 hashes under `.local/snapshots/`. Defaults to `initial` and refuses to replace a snapshot. |
| `verify [name]` | Rehash the installation and compare with a snapshot. A changed build, file addition, removal or edit causes a nonzero exit. |
| `pack NAME` | Pack prepared local content and verify its internal paths and hashes. No game needed. |
| `text audit` / `text status` | Verify local menu and subtitle resources or show the current language preference. |
| `text preview LANG` / `text set LANG` / `text restore` | Preview, apply or undo the per-user display language with the game closed. |
| `gbc inspect` | Check the pinned local Steam combat exports and examine both break routes. |
| `gbc build` | Check the source archive hash and build a private, local-only experiment. |
| `gbc build --load-check` | Build a separate idle-pose diagnostic to check the override path before testing the GBC candidate. |
| `gbc remove` / `menu remove` | Read-only inspection, local research builds and removal of previously recorded experiments. Installation is blocked on the signed Steam build. |

Close the game and let Steam finish updates before taking or comparing snapshots. A snapshot records the starting state, including existing mods. It cannot restore lost data. Back up anything irreplaceable separately before manual experiments. Use `snapshot after-update` for a new reference after an intentional update.

## What has actually been tested

The reference installation reports Steam app `816020`, build `8523149` and a UE 4.19 release marker. All six observed retail packages have V4 footers with encrypted indexes. Package metadata alone cannot identify combat logic or prove that an archive will load. No game, keys, executable modifications or third-party tools are distributed here.

On that build all 191 standalone `Movies/*.uasset` files including subfolders were tested locally. UAssetGUI 1.1.0 exported a zero-length text table as `null`. A direct no-edit round trip changed the file. The probe retries with `GatherableTextData` set to `[]` only when the direct result differs and the exported field is null. All 191 copies then matched the original hashes. See [UAssetAPI’s reader and writer](https://github.com/atenfyr/UAssetAPI/blob/v1.1.0/UAssetAPI/UAsset.cs) and the [local check](../jfcp/toolchain.py).

This result applies only to the tested media samples. A mismatch is a failed test. The [GBC builder](GBC.md) uses a separate fixed-size edit to the installed shared flow export. It does not reserialize combat data with UAssetGUI.

## Find candidates without mistaking movies for combat data

Run `python -m jfcp survey` to look at loose files. On the reference installation, the 191 assets split into 187 MP4 references, three with media player markers and one with media texture markers. All 170 files in `Movies/SkillAsset` referenced MP4 media. No loose `.uexp` files were present. This survey does not read inside PAKs.

To examine separate assets you have permission to use, keep copies of related files together in `.local/exports/`. Run `python -m jfcp survey --exports` and review `.local/reports/exports.json`. The report uses relative paths, presence of a companion `.uasset`, and literal markers. It includes no payloads.

[Olganix’s jumpforceTool](https://github.com/Olganix/jumpforceTool) documents a subset of `.uexp` files tagged `BNDFLL`. The survey flags that marker and hints for `.prm`, `.prmdef`, `.frmd`, `.asb` and `.apb`. These are search leads only. A string can occur incidentally, and absence of a marker cannot rule out gameplay data. Verify a candidate against a matched behavior change before attributing a function to it.

## Package an experiment

Use a separate name for each experiment, made of lowercase letters, numbers, hyphens or underscores. Place only your own prepared, cooked inputs under the exact staging tree. The following names illustrate the layout.

```text
.local/stage/gbc-01/
└── JUMP_FORCE/
    └── Content/
        └── Example/
            ├── Test.uasset
            └── Test.uexp
```

```powershell
python -m jfcp pack gbc-01
```

A standalone `.uasset` is allowed. A `.uexp` or `.ubulk` needs its sibling `.uasset`. Include every required sidecar for the specific asset. The packer cannot infer missing dependencies or validate cooked asset semantics. It rejects unrelated files, empty files and linked entries.

The generic `pack` command produces a V4 archive under `.local/builds/` with mount point `../../../` and a JSON record of each file hash. Changed inputs produce a separate build. It does not deploy anything. Its sidecar checks remain in place. Read-only inspection, local research builds and removal of previously recorded experiments. Installation is blocked on the signed Steam build.

## Contributor checks

```powershell
python -m unittest discover -s tests -v
node --check playtest/app.js
node --check menu/app.js
node feedback/render.cjs --check
node --test tests/playtest.test.js tests/feedback.test.js tests/menu.test.js tests/timing.test.js
python -m unittest discover -s tests -p steam_check.py -v
```

Run `python -m pip install -r requirements-menu.txt` in the test environment first. CI uses synthetic fixtures. Use Node 22+ and run `python -m jfcp tools` for the pinned packer on Windows 11 x64. The last command is optional. It reads your installed Steam archive, checks the avatar catalog and Lua routes, and builds, installs and removes test packages in temporary folders only. It never launches Steam or the game.

Keep private data, local exports, recordings, Steam manifests and generated packages outside Git. Check `git diff --cached --stat` before publishing. Share trimmed observations with timestamps instead of raw files. Include any AI contribution in the pull request description so the project history stays clear.
