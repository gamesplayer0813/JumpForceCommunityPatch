# Language settings

[English](LANGUAGES.md) · [简体中文](LANGUAGES.zh-CN.md) · [繁體中文](LANGUAGES.zh-TW.md) · [日本語](LANGUAGES.ja.md)

[Home](../README.md) · [Setup](DEVELOPMENT.md) · [Playtest log](../playtest/index.html)

**Windows 11 x64 and an installed Steam copy of JUMP FORCE are required for patch commands.** The toolkit, playtest page and game each have their own language selection.

| Language | JFCP code | Game setting | Installed STXT tag |
| --- | --- | --- | --- |
| English | `en` | `en` | EN |
| Simplified Chinese | `zh-CN` | `zh-Hans` | CN |
| Traditional Chinese | `zh-TW` | `zh-Hant` | TW |
| Japanese | `ja` | `ja` | JA |

## Toolkit and test log

The CLI defaults to the Windows display language, with English as the fallback. A command’s `--lang` takes priority over `JFCP_LANG`. Use `auto` to follow Windows. For example, `python -m jfcp --lang ja text preview en` previews an English game text preference in Japanese. In PowerShell, `$env:JFCP_LANG = "zh-TW"` changes the toolkit language for the current session.

The offline log follows the browser language until you select another language. The choice is saved in the browser when storage is available. The interface and Markdown report change together. Session JSON keeps stable case IDs, results and your original notes. Import an existing log without translating or retyping it.

## Compare text locally

Open [Launch-JFCP.cmd](../Launch-JFCP.cmd) after [setup](MENU.md) and choose **Game text**. Select menus and items, lobby and story, character lines or trial lines. Search a word or phrase in any supported language. Story results may contain spoilers.

The launcher reads one category on demand from the verified installation. It matches the table name and entry number across all four languages. Exact matches appear first. Refine a phrase if there are more than eight matches. Line wrapping, letter case and full-width forms are folded only for searching. Empty translations remain marked. The local service keeps the current category in memory, with no search history or text export.

This manual comparison works independently of the game's display language and audio. It does not recognize the screen or switch live subtitles.

## Game menus and subtitles

For game text, use **Steam Library → JUMP FORCE → Properties → General → Language** with the game closed. The Steam 3.02 title displayed English, Simplified Chinese and Traditional Chinese in local testing. Steam does not list Japanese as an interface choice.

**Temporary offline text** — On Steam build `8523149`, set the game's Steam language to **English** first. In [Launch-JFCP.cmd](../Launch-JFCP.cmd), select an offline destination, then choose English via Follow Steam, Simplified Chinese, Traditional Chinese or Japanese. The chosen menu and subtitle tables apply on the next launch. For a command-line Japanese session, run

```powershell
python -m jfcp offline play --start home --text ja
```

Other session codes are `--text zh-CN`, `--text zh-TW` and `--text steam`. The English container has room for all three alternate layouts. Other bases can follow Steam. The session does not edit Steam, audio, culture or the INI. Exit and wait for cleanup to restore the base text. Restore any earlier INI experiment separately.

**In-game result** — Japanese appeared on the title, avatar selection, skill names, lobby labels, offline counter and training rules. Some status labels still appeared in English. Story subtitles and all glyphs need a full run. The following INI commands are an independent diagnostic.

With Steam set to Simplified Chinese, the title stayed in Simplified Chinese for `Language=ja` and for the separate launch arguments `-language=ja`, `-language=en` and `-language=zh-Hant`. The game returned the INI file to its original bytes after exit. Use the commands below for experiments only. `text status` reports Steam’s selected language and any different mounted language. The mounted value lagged behind the display in both successful switch tests. Restore clears an obsolete receipt without rewriting a file if it already matches its backup.

1. Use `python -m jfcp text status` to inspect Steam’s language setting and the user override. Neither value alone proves what was rendered in-game.
2. Run `python -m jfcp text audit` to verify the installed language tables. Only counts and language codes go into `.local/reports/text-audit.json`.
3. Run `python -m jfcp text preview ja` for a read-only preview. Substitute any code above.
4. Close the game and run `python -m jfcp text set ja`. Restart the game from Steam. The tool never launches it.
5. Close the game again before switching to a different language or running `python -m jfcp text restore`. Keep `.local/game-text/restore.json` private until you restore.

Only `Language` under `[Internationalization]` is managed in `%LOCALAPPDATA%\JUMP_FORCE\Saved\Config\WindowsNoEditor\GameUserSettings.ini`. The first change saves a local recovery record. A sequence of changes can be undone in one step. Restore preserves later unrelated settings. If a different program changed the language itself, the tool refuses to overwrite it. Inspect the current language and your backup before resolving a conflict. The backup includes private settings. Never upload it.

The tool leaves `Culture`, `Locale`, audio settings, Steam preferences, save data, DLC and original packages alone. [Epic’s UE4 language and locale reference](https://dev.epicgames.com/documentation/en-us/unreal-engine/managing-the-active-culture-at-runtime?application_version=4.27) explains these separate preferences. The reference describes UE4 generally. JUMP FORCE can override them.

## Installed data and limits

The local build has 515 text tables per language. These cover 112 system tables, 303 lobby and story tables, 94 dialogue tables and 6 trial dialogue tables. All four variants contain the same 40,544 IDs. Of those, 12,788 are blank across all four. A blank row alone does not establish a missing translation.

| Variant | Nonempty | Empty here but populated elsewhere | System menu |
| --- | ---: | ---: | ---: |
| EN | 27,627 | 129 | 120/120 |
| CN | 27,574 | 182 | 120/120 |
| TW | 27,584 | 172 | 120/120 |
| JA | 27,728 | 28 | 120/120 |

The [session builder](../jfcp/game_overlay.py) reads the four installed text groups, checks each ID and reads all results back. It fills 10 Japanese dialogue gaps from local equivalents and skill names. Each Chinese variant receives 120 numbered appearance labels and three community-written lines. Remaining English fallbacks are confined to system tables, including platform-specific items, placeholders and notices. Counts are 9 for Japanese, 40 for Simplified Chinese and 30 for Traditional Chinese. The two font references per language do not guarantee glyph coverage.

[Steam’s language list](https://help.steampowered.com/en/wizard/HelpWithGameTechnicalIssue?appid=816020) distinguishes supported interface languages from Japanese audio. The Japanese menu option is a community experiment. No original game text or voice assets ship with JFCP.

Check the title screen, system menu, lobby dialogue, a voiced scene with subtitles enabled and a battle line. Note missing glyphs, overflow, fallback text and any voice change. Restore and compare. If the game ignores the preference, use [Steam’s per-game language selector](https://help.steampowered.com/en/faqs/view/4984-C127-121D-B3F2) for a supported language. Do not edit Steam manifests or change the account region.
