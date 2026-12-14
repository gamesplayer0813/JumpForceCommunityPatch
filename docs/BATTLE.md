# Automated GBC tests

[English](BATTLE.md) · [简体中文](BATTLE.zh-CN.md) · [繁體中文](BATTLE.zh-TW.md) · [日本語](BATTLE.ja.md)

[Setup](MENU.md) · [Guard rules and manual controls](GBC.md) · [Development](DEVELOPMENT.md)

Requires an owned, installed Steam copy of JUMP FORCE on Windows 11 x64, build `8523149`. Complete setup first. Use only offline. Keep generated packages, journals, saves and game files private.

## What worked on 2026-12-14

On a PC with an existing alternate launcher, Steam started the game three times while Windows was locked. The shipping process opened the temporary package each time. None of the runs reported the lobby callback, including one with the original opening movie and `-unattended`. These observations cannot distinguish a title or avatar prompt from unavailable Lua file I/O. **Zero live bouts were confirmed from a locked start.** Entering the lobby first and then locking Windows has passed simulation and awaits live verification.

## Check without launching the game

Run [Check-GBC.cmd](../Check-GBC.cmd) or use one of the first two commands below from the repository root. The second requires Windows to be locked at every sample. The third command only rebuilds the summary.

```powershell
.\.venv\Scripts\python.exe -m jfcp battle check
.\.venv\Scripts\python.exe -m jfcp battle check --locked
.\.venv\Scripts\python.exe -m jfcp battle report
```

The checker reads verified local Steam data, builds six temporary packages, reads the flows and Lua back, and supplies simulated inputs to the installed callbacks. Each case checks the one-use permit and compares the on-disk journal with an in-memory trace. It leaves Steam, the installation, saves and desktop alone.

| Case | A · Original guard rules | B · Candidate |
| --- | --- | --- |
| `neutral` Standalone ground MAX | Break | Break |
| `pressure` Blocked opener immediately into MAX | Break | Hold |
| `recovered` Finish the opener’s recovery before MAX | Break | Break |

All six simulations matched while locked. The checker also read back 142 modified openers across 68 actor tables. Of 155 reviewed MAX timelines, 145 have a direct pair and 10 remain unpaired. The simulation assumes guarded contact, an active break window and a previous action that tracks existing guard stun. The actual first actionable frame, [switches and assists](GBC.md#practice) still require live tests.

## Try a live bout

[Arm-GBC.cmd](../Arm-GBC.cmd) starts the B pressure trial. Exit any other game session first. Pass the title and avatar screens normally and enter the **offline lobby**. When the console reports that the lobby is ready, press Win + L yourself. The runner only reads the Windows lock state. It never locks or unlocks Windows, enters credentials, clicks, types or simulates a controller. The trial waits for installation and checks story progress and the offline lobby state before requesting combat.

```powershell
.\.venv\Scripts\python.exe -m jfcp battle run --variant B --case pressure --wait-for-lock --timeout 420
.\.venv\Scripts\python.exe -m jfcp battle run --variant A --case neutral --locked
.\.venv\Scripts\python.exe -m jfcp battle suite --locked
```

- `run` defaults to A and `neutral`. With `--wait-for-lock`, the runner issues a one-use permit only after lobby readiness and Windows lock are observed. With `--locked`, start locked and stay locked. An observed unlock disqualifies that locked run. Choose only one lock option.
- `suite` launches A and B separately for each case. An inconclusive run stops the batch. The runner allows 120 seconds for the game process and then 240 seconds for the lobby. `--timeout` sets the latter to 45–600 seconds. Optional `--short-intro` requires the intro dependencies.
- Goku faces a guard-only Vegeta in New York. The round lasts 25 seconds with zero EXP and gold rewards. The script enters the release action from idle or after a blocked opening punch. It skips manual charging. Stay out of ordinary matches and online play while the test package is present.
- The runner backs up the last saved game. It requests normal exit only for the newly observed game instance with matching session, path, PID and creation time. It never forces termination. If the game stays open, leave the console running and exit the game normally. After interruption, close the game and run `python -m jfcp offline restore`. The game may autosave. The runner never overwrites the save.

## Read the evidence

See `.local/reports/gbc-auto/summary-en.md`. Each run has a separate folder. Asset simulations produce `checks.json`. Steam attempts produce `result.json` and `events.log`. Lock checks are periodic samples. File use, lobby readiness, the battle request and combat observations are separate milestones.

A live verdict requires the permit, the specified action sequence, a positive result signal, return to the lobby and verified cleanup. The observer keeps the original guard AI callback. Action 123 or its post-break signal 174 identifies a break. Signal 175 follows the protected exit. These two diagnostic actions can change what happens later in the round. Callback ordinals are not game frames. Missing, conflicting, out-of-order or interrupted evidence is inconclusive. The absence of a break alone never counts as a hold.

Exit code 0 means the requested check completed and matched expectations. Code 1 covers incomplete, inconclusive or mismatched trials and environment errors. Generating the summary does not replay a bout.

The runner reads the [Windows session flag](https://learn.microsoft.com/en-us/windows/win32/api/wtsapi32/ns-wtsapi32-wtsinfoex_level1_w) and uses [Restart Manager’s file query](https://learn.microsoft.com/en-us/windows/win32/api/restartmanager/nf-restartmanager-rmgetlist) to check only the test process’s use of specific files.
