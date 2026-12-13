# Developer setup

[Home](../README.md) · [Test plan](ROADMAP.md)

## Windows x64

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

## Commands

Run `python -m jfcp` followed by a command below. The toolkit never installs a mod or launches the game.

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

Close the game and let Steam finish updates before taking or comparing snapshots. A snapshot records the starting state, including existing mods. It cannot restore lost data. Back up anything irreplaceable separately before manual experiments. Use `snapshot after-update` for a new reference after an intentional update.

## What has actually been tested

The reference installation reports Steam app `816020`, build `8523149` and a UE 4.19 release marker. All six observed retail packages have V4 footers with encrypted indexes. Package metadata alone cannot identify combat logic or prove that an archive will load. No game, keys, executable modifications or third-party tools are distributed here.

On that build all 191 standalone `Movies/*.uasset` files including subfolders were tested locally. UAssetGUI 1.1.0 exported a zero-length text table as `null`. A direct no-edit round trip changed the file. The probe retries with `GatherableTextData` set to `[]` only when the direct result differs and the exported field is null. All 191 copies then matched the original hashes. See [UAssetAPI’s reader and writer](https://github.com/atenfyr/UAssetAPI/blob/v1.1.0/UAssetAPI/UAsset.cs) and the [local check](../jfcp/toolchain.py).

This result applies only to the tested media samples. It does not establish safe editing for split assets, character data or a modified asset. A mismatch is a failed test. The next technical step is to identify a usable, authorized source of combat data and prove a reversible offline loading path with original test content.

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

The output under `.local/builds/` includes a V4 archive with mount point `../../../` and a JSON record of each file hash. The filename includes the archive hash. Changed inputs produce a separate build. No signing, deployment or automatic loading is attempted. To discard an unused experiment, remove only its local staging folder and corresponding build outputs. The game has nothing to uninstall.

## Contributor checks

```powershell
python -m unittest discover -s tests -v
node --check playtest/app.js
node --test tests/playtest.test.js
```

The Node.js tests use its built-in test runner. Use Node 22+ for these checks. On Windows, run `python -m jfcp tools` first to enable the real packaging integration test. CI uses synthetic fixtures and needs no installed game.

Keep private data, local exports, recordings, Steam manifests and generated packages outside Git. Check `git diff --cached --stat` before publishing. Share trimmed observations with timestamps instead of raw files. Include any AI contribution in the pull request description so the project history stays clear.
