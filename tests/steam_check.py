"""Opt-in verification using a local Steam install. Never deploys to the actual game."""

import io
import shutil
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from jfcp import (
    asta,
    battle_check,
    battle_lab,
    battle_probe,
    battle_watch,
    deployment,
    game_overlay,
    game_text,
    gbc,
    gbc_actors,
    gbc_charge,
    gbc_coverage,
    menu,
    menu_data,
    menu_lua,
    offline,
    offline_session,
)
from jfcp.avatar_catalog import RESIDENT, Catalog, rows
from jfcp.combat import EXPORTS, Export, members, read_export, sha, steam_source
from jfcp.files import LOCAL, digest, read_json
from jfcp.game import PAKS, locate
from jfcp.guard_flow import EXPERIMENT, GUARD, STOCK, Graph
from jfcp.load_check import STAND
from jfcp.text_ini import Settings
from jfcp.text_lookup import TextLookup, folded, read_group
from jfcp.text_tables import GROUPS, PROFILES, RECORDS, audit, read_language
from jfcp.toolchain import REPAK
from test_menu import exercise


class SteamCheck(unittest.TestCase):
    def test_six_automated_bouts_are_packaged_and_simulated_without_steam_or_save_access(self):
        real = locate(LOCAL)
        with tempfile.TemporaryDirectory(dir=LOCAL) as tmp:
            local = Path(tmp)
            exe = REPAK.path(local)
            exe.parent.mkdir(parents=True)
            shutil.copyfile(REPAK.checked(LOCAL), exe)
            with (
                patch.object(offline_session.launch, "start_steam", side_effect=AssertionError),
                patch.object(offline_session, "publish", side_effect=AssertionError),
                patch.object(offline_session.save_copy, "capture", side_effect=AssertionError),
            ):
                output, report = battle_check.check(local, real)
            self.assertEqual(read_json(output), report)
            self.assertTrue(report["verified"])
            self.assertEqual(report["live_bouts"], 0)
            self.assertEqual(report["matrix"]["tables"], 68)
            self.assertEqual(report["matrix"]["changed_rows"], 142)
            self.assertEqual(len(report["matrix"]["paired_timelines"]), 145)
            self.assertEqual(len(report["matrix"]["unpaired_timelines"]), 10)
            self.assertEqual(
                report["matrix"]["controls"]["air"]["still_locked"]["candidate_port"], 49
            )
            self.assertEqual(
                report["matrix"]["controls"]["air"]["first_free"]["candidate_port"], 47
            )
            self.assertFalse(report["game_started"])
            self.assertEqual(len(report["checks"]), 6)
            self.assertEqual(len(set(r["asset_sha256"] for r in report["checks"])), 6)
            for r in report["checks"]:
                candidate = r["variant"] == "B"
                hold = candidate and r["case"] == "pressure"
                self.assertEqual(r["entries"], 75 if candidate else 4)
                self.assertEqual(r["contact_id"], 200 if candidate else 201)
                self.assertEqual(r["asset_tick_60hz"], 16 if candidate else 20)
                self.assertEqual(r["early_recovery_on_block"], candidate)
                self.assertIn("SENSOR", r["events"])
                self.assertTrue(r["disk_handshake_verified"])
                self.assertEqual(r["outcome"], "held" if hold else "broken")
                self.assertEqual(r["decision_port"], 49 if hold else 48)
                self.assertEqual(r["events"][-1], "RETURN")
            self.assertEqual(list(output.parent.iterdir()), [output])

    def test_automated_observer_only_changes_training_ai_and_sample_slots(self):
        pak = steam_source(locate(LOCAL), full_hash=False)
        self.assertIsInstance(battle_watch.locked(), bool)
        with tempfile.TemporaryDirectory(dir=LOCAL) as tmp:
            log = battle_probe.Journal.create(Path(tmp))
            data = battle_probe.instruments(pak, log)
            for key, spec, expected in (
                (
                    battle_probe.AI_BINDER,
                    battle_probe.AI,
                    {battle_probe.SENSOR, battle_probe.SPARE},
                ),
                (menu.SCRIPT, menu.SCRIPTS, {menu_lua.DESK, menu_lua.UNUSED}),
                ("resident_param", RESIDENT, {battle_lab.MASTER, battle_lab.SETTINGS}),
            ):
                old, new = read_export(pak, spec), data[menu.entry(key)]
                first, second = members(old), members(new)
                self.assertEqual(first.keys(), second.keys())
                self.assertEqual(len(old), len(new))
                self.assertEqual(
                    {k for k, v in first.items() if v.read(old) != second[k].read(new)}, expected
                )
            self.assertEqual(log.read(), b"")
            self.assertFalse(log.permit.exists())
            self.assertEqual(
                battle_probe.simulate(data, log, [], 0),
                b"SENSOR\nDESK\nINIT\nSTORY\n",
            )

    def test_practice_controls_stock_fights_and_installed_lobby_callbacks(self):
        pak = steam_source(locate(LOCAL), full_hash=False)
        source = read_export(pak, RESIDENT)
        directory = members(source)
        for route, drill in battle_lab.DRILLS.items():
            with self.subTest(route=route):
                base, report = offline.payloads(pak, "zh-CN", offline.Options(route))
                trial, audit = offline.payloads(
                    pak,
                    "zh-CN",
                    offline.Options(route, guard=route == "gbc-lab", tracking=route == "asta-lab"),
                )
                self.assertEqual(len(base), 6)
                self.assertEqual(report["lab"]["group"], "A")
                self.assertEqual(audit["lab"], {**report["lab"], "group": "B"})
                self.assertFalse(audit["lab"]["runtime_verified"])
                extra = trial.keys() - base.keys()
                self.assertEqual(len(extra), 72 if route == "gbc-lab" else 1)
                self.assertEqual(gbc.ENTRY in extra, route == "gbc-lab")
                self.assertEqual(asta.ENTRY in extra, route == "asta-lab")
                for name in (menu.SCRIPT, "resident_param"):
                    self.assertEqual(base[menu.entry(name)], trial[menu.entry(name)])
                new = base[menu.entry("resident_param")]
                self.assertEqual(directory, members(new))
                fields = {battle_lab.MASTER: (128, 2), battle_lab.SETTINGS: (32, 1110)}
                if route == "asta-lab":
                    fields[battle_lab.UNITS] = (168, 700800)
                self.assertEqual(audit["lab"]["one_shot_awakening_requested"], route == "asta-lab")
                for key, member in directory.items():
                    if key not in fields:
                        self.assertEqual(member.read(source), member.read(new), key)
                        continue
                    width, target = fields[key]
                    old, now = (list(rows(member.read(b), width)) for b in (source, new))
                    self.assertEqual(
                        [r[1] for r, s in zip(old, now, strict=True) if r != s], [target]
                    )
                    row = next(r for r in now if r[1] == target)
                    if key == battle_lab.MASTER:
                        self.assertEqual(row[11 : 11 + len(drill.team)], drill.team)
                        self.assertEqual(row[14:17], (1110, -1, -1))
                        self.assertEqual(row[17], 700300 if route == "asta-lab" else -1)
                        self.assertEqual(row[18:25], (-1,) * 7)
                        self.assertEqual(row[27:31], (0, 0, 1, drill.ai))
                    elif key == battle_lab.UNITS:
                        self.assertEqual(row[6:11], (0, 2, 45, 0, 100))
                        before = next(r for r in old if r[1] == target)
                        self.assertEqual(
                            [i for i in range(len(row)) if before[i] != row[i]], [7, 8, 10]
                        )
                    else:
                        self.assertEqual(row[4:], (10, 100140, drill.ai, 10))
                for group, entries in (("A", base), ("B", trial)):
                    for language, (tag, _) in PROFILES.items():
                        text = entries[menu.entry("lobbytext_" + tag)]
                        sheet = members(text)[menu_data.SHEET].read(text)
                        labels = menu_data.messages(sheet, tag)
                        self.assertEqual(
                            [labels[i] for i in (80, 81, 82)],
                            battle_lab.labels(language, drill, group),
                        )
        data = base[menu.entry(menu.SCRIPT)]
        scripts = members(data)
        code = [
            scripts[k].read(data)
            for k in (
                "0000_System.lua",
                "1000_ProxyApiWrapper.lua",
                "1006_Network.lua",
                "2000_LuaApi.lua",
                menu_lua.DESK,
            )
        ]
        lua = menu_lua.runtime()
        run = lua.execute(Path(__file__).with_name("menu_harness.lua").read_bytes(), *code)
        for replies, expected in (([1], 0), ([0, 0, -1], 2)):
            result = run(lua.table_from(replies), True, 200, False, None, None, None, None, True)
            self.assertEqual(
                result.decode(), "registered," + "80/81/82,practice," * expected + "80/81/82"
            )

    def test_practice_japanese_overlay_and_disposable_rollback(self):
        real = locate(LOCAL)
        with tempfile.TemporaryDirectory(dir=LOCAL) as tmp:
            local, game = Path(tmp) / "local", Path(tmp) / "game"
            exe = REPAK.path(local)
            exe.parent.mkdir(parents=True)
            shutil.copyfile(REPAK.checked(LOCAL), exe)
            (game / PAKS).mkdir(parents=True)
            sig = offline_session.SOURCE
            shutil.copyfile(real / PAKS / sig, game / PAKS / sig)
            with (
                patch.object(offline, "steam_language", return_value="en"),
                patch.object(deployment, "closed_game"),
            ):
                for group in ("A", "B"):
                    opt = offline.Options("gbc-lab", "ja", guard=group == "B")
                    built = offline.build(local, real, opt)
                    offline_session.publish(local, game, built)
                    archive = offline_session.folder(game) / offline_session.PAK
                    text = subprocess.check_output(
                        [exe, "get", archive, menu.entry("lobbytext_EN")], timeout=30
                    )
                    sheet = members(text)[menu_data.SHEET].read(text)
                    labels = battle_lab.labels("ja", battle_lab.DRILLS["gbc-lab"], group)
                    self.assertEqual(menu_data.messages(sheet, "EN")[80], labels[0])
                    self.assertTrue(offline_session.restore(local, game))
                    self.assertEqual(list((game / PAKS).iterdir()), [game / PAKS / sig])
            for name in ("gbc-lab-A.json", "gbc-lab-B.json"):
                self.assertTrue((local / "reports" / name).is_file())
            session = offline.compare_reports(
                read_json(local / "reports" / "gbc-lab-A.json"),
                read_json(local / "reports" / "gbc-lab-B.json"),
            )
            self.assertEqual(session["rows"], {})
            self.assertEqual(session["startCase"], "GBC-06")
            self.assertIn("ja", session["setup"])

    def test_asta_pair_separate_english_and_chinese_overlay_logs(self):
        real = locate(LOCAL)
        with tempfile.TemporaryDirectory(dir=LOCAL) as tmp:
            local = Path(tmp) / "local"
            exe = REPAK.path(local)
            exe.parent.mkdir(parents=True)
            shutil.copyfile(REPAK.checked(LOCAL), exe)
            with (
                patch.object(offline, "steam_language", return_value="en"),
                patch.object(offline_session, "publish", side_effect=AssertionError),
                patch.object(offline_session.save_copy, "capture", side_effect=AssertionError),
                patch.object(offline_session.launch, "start_steam", side_effect=AssertionError),
            ):
                records = []
                for language in ("en", "zh-TW"):
                    path = offline.pair(local, real, offline.Options("asta-lab", language))
                    records.append(path)
                    form = read_json(path)
                    self.assertEqual(form["rows"], {})
                    self.assertEqual(form["startCase"], "AST-07")
                    self.assertIn(language, form["setup"])
                    for group, field in (("A", "reference"), ("B", "candidate")):
                        report = read_json(local / "reports" / f"asta-lab-{group}.json")
                        self.assertIn(report["archive_sha256"], form[field])
                        self.assertTrue(report["lab"]["one_shot_awakening_requested"])
                self.assertNotEqual(*records)
                self.assertTrue(all(path.is_file() for path in records))

    def test_guard_release_scope_and_isolation_from_tracking(self):
        pak = steam_source(locate(LOCAL), full_hash=False)
        entries, report = offline.payloads(
            pak, "zh-CN", offline.Options(start="original", guard=True)
        )
        self.assertEqual(len(entries), 72)
        self.assertNotIn(asta.ENTRY, entries)
        self.assertEqual(report["guard"]["manifest_sha256"], gbc_charge.MANIFEST_SHA256)
        self.assertEqual(report["guard"]["opener_rows"], 142)
        self.assertEqual(report["guard"]["actor_tables"], 68)
        self.assertEqual(report["guard"]["max_timelines_checked"], 155)
        coverage = report["guard"]["release_coverage"]
        self.assertEqual(coverage["frame_binders"], 73)
        self.assertEqual(coverage["initial_roster_ids_with_pairs"], 43)
        self.assertEqual(coverage["paired_timelines"], 145)
        self.assertEqual(coverage["without_max_timeline"], ["chr2120", "chr2350"])
        self.assertEqual(len(coverage["unpaired_timelines"]), 10)
        self.assertIn(["chr0150", 300313], coverage["unpaired_timelines"])
        windows = {(w["owner"], w["motion"]): w["pairs"] for w in coverage["windows"]}
        self.assertEqual(len(windows), 155)
        self.assertEqual(windows["chr0000", 300303][0]["ticks"], [16, 20, 22])
        self.assertEqual(windows["chr0040", 300303][0]["ticks"], [10, 14, 16])
        self.assertEqual(windows["chr0150", 300303][0]["ticks"], [8, 13, 15])
        self.assertEqual(windows["chr0150", 300313], [])
        self.assertEqual(len(windows["chr1030", 300303]), 2)
        self.assertEqual(windows["chr0350", 305503][0]["follow"], 201)
        self.assertEqual(len(report["guard"]["ground_control_tables"]), 16)
        self.assertTrue(
            {"chr0000", "chr0040", "chr0150"} <= set(report["guard"]["ground_control_tables"])
        )
        views = report["guard"]["recovery_controls"]
        self.assertEqual(set(views), {"common", "chr1960", "chr1970"})
        for control in views.values():
            self.assertEqual(control["motion"], 100500)
            self.assertEqual(control["ordinary"]["direct_targets"], [99, 104, 14, 14, 1, None])
            self.assertEqual(control["charged"]["direct_targets"], [123, 123, None])
            self.assertFalse(control["actual_response_time_known"])
        self.assertFalse(any("frmd" in path for path in entries))
        origin = read_export(pak, EXPORTS["common_action_flow"])
        updated = entries[gbc.ENTRY]
        changes = {
            k for k, item in members(origin).items() if item.read(origin) != item.read(updated)
        }
        self.assertEqual(changes, {GUARD, "common" + gbc_charge.GROUND, "common" + gbc_charge.AIR})
        for owner, pairs in report["guard"]["paired_rows"].items():
            original = read_export(pak, Export(*gbc_coverage.PROFILES[owner]))
            new = entries[menu.entry(owner + "_action")]
            before, after = members(original), members(new)
            self.assertEqual(before, after)
            key = owner + "_attack.prm"
            self.assertEqual(
                [k for k, v in before.items() if v.read(original) != v.read(new)], [key]
            )
            old_rows = gbc_coverage.attack_rows(before[key].read(original))
            new_rows = gbc_coverage.attack_rows(after[key].read(new))
            for old, now in zip(old_rows, new_rows, strict=True):
                if old[1] in pairs:
                    self.assertEqual((now[25], now[29], now[44]), (5, 94, 0))
                    self.assertTrue(
                        all(old[i] == now[i] for i in range(52) if i not in (25, 29, 44))
                    )
                else:
                    self.assertEqual(old, now)
        combined, more = offline.payloads(pak, "zh-CN", offline.Options(guard=True, tracking=True))
        self.assertTrue(entries.keys() <= combined.keys())
        for path, data in entries.items():
            self.assertEqual(combined[path], data)
        self.assertEqual(more["tracking"]["changed_bits"], 1)
        self.assertNotIn(menu.entry("resident_param"), combined)

    def test_installed_overlay_gameplay_gaps_and_no_audio(self):
        pak = steam_source(locate(LOCAL), full_hash=False)
        for lang, fills, other in [("zh-CN", 123, 40), ("zh-TW", 123, 30), ("ja", 10, 9)]:
            with self.subTest(language=lang):
                entries, report = game_overlay.overlay(pak, lang, True)
                self.assertEqual(set(entries), {menu.entry(group + "_EN") for group in GROUPS})
                self.assertEqual(sum(x["entries"] for x in report.values()), 40544)
                self.assertEqual(sum(x["gap_labels"] for x in report.values()), fills)
                self.assertEqual(report["systemtext"]["english_fallbacks"], other)
                self.assertEqual(report["lobbytext"]["labels"], len(menu.KEYS))
                for group in ("lobbytext", "voicetext", "trial_voicetext"):
                    self.assertEqual(report[group]["english_fallbacks"], 0)

    def test_build_every_option_and_restore_on_disposable_installation(self):
        real = locate(LOCAL)
        with tempfile.TemporaryDirectory(dir=LOCAL) as temp:
            location = Path(temp)
            local, game = location / "local", location / "fake"
            exe = REPAK.path(local)
            exe.parent.mkdir(parents=True)
            shutil.copyfile(REPAK.checked(LOCAL), exe)
            (game / PAKS).mkdir(parents=True)
            source = offline_session.SOURCE
            shutil.copyfile(real / PAKS / source, game / PAKS / source)
            options = offline.Options("home", "ja", guard=True, tracking=True)
            with patch.object(offline, "steam_language", return_value="en"):
                built = offline.build(local, real, options)
            with patch.object(deployment, "closed_game"):
                offline_session.publish(local, game, built)
                target = offline_session.folder(game)
                self.assertEqual(digest(target / offline_session.PAK), built.checksum)
                self.assertEqual(
                    digest(target / offline_session.COMPANION), digest(game / PAKS / source)
                )
                text = subprocess.check_output(
                    [exe, "get", target / offline_session.PAK, menu.entry("lobbytext_EN")],
                    timeout=30,
                )
                sheet = members(text)[menu_data.SHEET].read(text)
                self.assertEqual(menu_data.messages(sheet, "EN")[80], menu.labels("ja")[0])
                self.assertTrue(offline_session.restore(local, game))
                self.assertEqual(list((game / PAKS).iterdir()), [game / PAKS / source])

    def test_asta_skill_link_and_one_bit_homing_experiment(self):
        pak = steam_source(locate(LOCAL), full_hash=False)
        before = read_export(pak, EXPORTS["common_action"])
        output, report = asta.candidate(pak)
        self.assertTrue(report["skill_link_verified"])
        self.assertFalse(report["in_game_move_verified"])
        self.assertFalse(report["tracking_improvement_verified"])
        self.assertTrue(report["listed_for_avatars"])
        self.assertIn(asta.SKILL, Catalog(pak).groups["ultimate"])
        motion = report["frame_data"]["chr0420"]
        self.assertAlmostEqual(motion["approach"]["duration_seconds"], 17 / 60)
        self.assertEqual(motion["approach"]["contacts_seconds"], [])
        self.assertEqual(motion["loop"]["contacts_seconds"][0][:2], (1420400, 0))
        self.assertEqual(len(report["frame_data"]["chr0430"]["approach"]["contacts_seconds"]), 1)
        self.assertEqual(report["homing_experiment"]["skill"], 42003)
        self.assertEqual(report["homing_experiment"]["enabled_before_among_turn_matches"], [341])
        self.assertEqual(len(report["same_turn_in_both_stages"]), 14)
        self.assertEqual(sum((a ^ b).bit_count() for a, b in zip(before, output, strict=True)), 1)
        self.assertEqual(sha(output), asta.CANDIDATE_BINDER)

    def test_character_guard_references(self):
        report = gbc_actors.inspect(steam_source(locate(LOCAL), full_hash=False))
        self.assertEqual((report["records"], report["actor_ids"]), (104, 63))
        self.assertEqual(report["members"], report["parsed"] + len(report["unclassified"]))
        names = {row["owner"] for row in report["findings"] if row["guard_hit_name"]}
        self.assertTrue({"chr1960", "chr1970"} <= names)
        self.assertEqual(len(report["attack_ids_without_indexed_flow"]), 10)

    def test_menu_and_dialogue_lookup_without_logging_game_text(self):
        pak = steam_source(locate(LOCAL), full_hash=False)
        lookup = TextLookup(pak)
        for group in GROUPS:
            with self.subTest(group=group):
                rows = read_group(pak, "ja", group)
                candidates = [folded(text) for text in rows.values() if text.strip()]
                phrase = max((s for s in candidates if s.isprintable() and len(s) <= 96), key=len)
                result = lookup.search(group, phrase)
                self.assertTrue(
                    any(folded(row["text"]["ja"]) == phrase for row in result["matches"])
                )
                self.assertTrue(
                    all(row["text"].keys() == PROFILES.keys() for row in result["matches"])
                )

    def test_local_avatar_catalog(self):
        catalog = Catalog(steam_source(locate(LOCAL), full_hash=False))
        self.assertEqual(len(catalog.rules), 51423)
        expected = {"move": 134, "ultimate": 22, "modifier": 43, "jskill": 270}
        for code in PROFILES:
            lookup = catalog.localized(code)
            for group, size in expected.items():
                self.assertEqual(len(lookup[group]), size)
                self.assertTrue(all(name for _, name in lookup[group]))
        catalog.validate("moves", {"move1": 0, "ultimate": 3})
        catalog.validate("looks", {"top": 8001, "bottom": 9001})
        with self.assertRaises(ValueError):
            catalog.validate("looks", {"top": 8017, "bottom": 9000})

    def test_steam_shortcuts_with_no_game_or_network(self):
        pak = steam_source(locate(LOCAL), full_hash=False)
        original, scripts, report = menu.inspect(pak)
        payloads = menu.candidate(pak, original, scripts, report)
        expected = {
            "offline": "offline",
            "online": "login,ok,online",
            "missions": "mission",
            "shop": "shop",
            "upgrade": "upgrade",
            "viewer": "viewer",
            "story": "",
            "avatar": "94/95/96",
        }
        with tempfile.TemporaryDirectory(dir=LOCAL) as temp:
            local = Path(temp)
            exe = REPAK.path(local)
            exe.parent.mkdir(parents=True)
            shutil.copyfile(REPAK.checked(LOCAL), exe)
            for route, event in expected.items():
                with self.subTest(route=route):
                    data = menu_lua.patch_scripts(original, scripts, route)
                    payloads[menu.entry(menu.SCRIPT)] = data
                    built = menu.build(local, payloads, route)
                    self.assertEqual(digest(built), menu.PACKAGES[route].sha256)
                    directory = members(data)
                    code = [
                        directory[name].read(data)
                        for name in (
                            "0000_System.lua",
                            "1000_ProxyApiWrapper.lua",
                            "1006_Network.lua",
                            "2000_LuaApi.lua",
                            menu_lua.DESK,
                        )
                    ]
                    lua = menu_lua.runtime()
                    run = lua.execute(
                        Path(__file__).with_name("menu_harness.lua").read_bytes(), *code
                    )
                    result = run(lua.table(), True, 200, False, 19).decode()
                    sequence = ["registered", event]
                    sequence.append("80/81/82/83")
                    self.assertEqual(result, ",".join(filter(None, sequence)))

    def test_menu_package_original_callbacks_and_private_rollback(self):
        pak = steam_source(locate(LOCAL), full_hash=True)
        original, scripts, report = menu.inspect(pak)
        payloads = menu.candidate(pak, original, scripts, report)
        self.assertEqual(len(payloads), 5)
        with tempfile.TemporaryDirectory(dir=LOCAL) as temp:
            local = Path(temp) / "toolkit"
            exe = REPAK.path(local)
            exe.parent.mkdir(parents=True)
            shutil.copyfile(REPAK.checked(LOCAL), exe)
            fake = Path(temp) / "模擬 Steam インストール"
            (fake / PAKS).mkdir(parents=True)
            built = menu.build(local, payloads)
            self.assertEqual(menu.build(local, payloads), built)
            deployment.install(local, fake, built, "home", menu.PACKAGE, menu.RECEIPT)
            target = deployment.destination(fake, menu.PACKAGE)
            self.assertEqual(digest(target), menu.PACKAGE.sha256)
            for path, data in payloads.items():
                self.assertEqual(
                    subprocess.check_output([exe, "get", target, path], timeout=30), data
                )

            updated = payloads[menu.entry(menu.SCRIPT)]
            before, after = members(original), members(updated)
            changed = {k for k, v in before.items() if v.read(original) != after[k].read(updated)}
            self.assertEqual(changed, {menu_lua.DESK, menu_lua.UNUSED})
            # Only load these exact digest-pinned chunks inside the fixture environment.
            code = [
                after[name].read(updated)
                for name in (
                    "0000_System.lua",
                    "1000_ProxyApiWrapper.lua",
                    "1006_Network.lua",
                    "2000_LuaApi.lua",
                    menu_lua.DESK,
                )
            ]
            exercise(self, menu_lua.runtime(), code)
            for code, (tag, _) in PROFILES.items():
                old = read_export(pak, Export(*RECORDS[tag]["lobbytext"]))
                new = payloads[menu.entry("lobbytext_" + tag)]
                directory = members(new)
                for name, entry in members(old).items():
                    expected = menu_data.messages(entry.read(old), tag)
                    if name == menu_data.SHEET:
                        expected.update(enumerate(menu.labels(code), menu_data.FIRST_ID))
                    self.assertEqual(menu_data.messages(directory[name].read(new), tag), expected)
                self.assertEqual(report["languages"][code]["preserved"], 6843)

            with self.assertRaises(ValueError):
                gbc.remove(local, fake)
            deployment.remove(local, fake, menu.PACKAGES, menu.RECEIPT)
            self.assertFalse((local / menu.RECEIPT).exists())
            self.assertEqual(list((fake / PAKS).iterdir()), [])

    def test_feedback_evidence_labels(self):
        """Check text presence only. No display or gameplay conclusions follow."""
        pak = steam_source(locate(LOCAL), full_hash=False)
        ids = {
            "E-SystemMenu": (3, 6, 8, 9, 16, 43, 48, 83, 84, 85, 86, 87, 95, 100, 101),
            "F-BattleCounter": (6, 8, 13, 14, 15, 29, 49),
            "P-Pause": (4, 7, 8, 14, 29, 46),
            "D-Battle": (37, 39),
            "R-ETC": (105, 127, 148, 151, 170),
            "K-TipsInfo": (9, 19, 27, 28, 29, 30, 31, 45, 46),
            "K-BattleTutorial": (1013, 1014, 2005, 3007, 3008),
            "P-ActionInfo": (5,),
        }
        self.assertEqual(sum(map(len, ids.values())), 50)
        for locale in PROFILES:
            rows = read_language(pak, locale)
            for table, keys in ids.items():
                for key in keys:
                    with self.subTest(locale=locale, table=table, key=key):
                        self.assertTrue(rows["systemtext", table + ".stx", key])

    def test_installed_text_and_settings_copy_only(self):
        game = locate(LOCAL)
        pak = steam_source(game, full_hash=False)
        live = game_text.config_path()
        original = game_text.file_data(live)
        with tempfile.TemporaryDirectory() as work, redirect_stdout(io.StringIO()):
            local = Path(work).resolve()
            self.assertFalse(local.is_relative_to(game))
            stats = audit(pak, local)
            self.assertEqual(stats["rows_per_language"], 40544)
            self.assertEqual(stats["blank_in_all"], 12788)
            copied = local / "user" / game_text.CONFIG
            if original is not None:
                copied.parent.mkdir(parents=True)
                copied.write_bytes(original)
            with (
                patch.object(game_text, "config_path", return_value=copied),
                patch.object(game_text, "closed_game"),
            ):
                for code, (_, culture) in PROFILES.items():
                    self.assertEqual(stats["languages"][code]["system_menu_nonempty"], 120)
                    self.assertEqual(stats["languages"][code]["font_references"], 2)
                    before = game_text.file_data(copied)
                    game_text.execute(local, game, "preview", code)
                    self.assertEqual(game_text.file_data(copied), before)
                    game_text.execute(local, game, "set", code)
                    self.assertEqual(Settings.read(copied.read_bytes()).language, culture)
                game_text.execute(local, game, "restore", None)
            self.assertEqual(game_text.file_data(copied), original)
            self.assertEqual(game_text.file_data(live), original)

    def test_private_packages_and_disposable_installation(self):
        game = locate(LOCAL)
        pak = steam_source(game, full_hash=True)
        original = read_export(pak, EXPORTS["common_action_flow"])
        reference = members(original)
        with tempfile.TemporaryDirectory() as folder:
            scratch = Path(folder).resolve()
            self.assertFalse(scratch.is_relative_to(game))
            for kind, member_name, changes, routes in (
                ("gbc", GUARD, 26, EXPERIMENT),
                ("load-check", STAND, 3, STOCK),
            ):
                with self.subTest(kind=kind):
                    config = scratch / kind / "toolkit"
                    exe = REPAK.path(config)
                    exe.parent.mkdir(parents=True)
                    shutil.copyfile(REPAK.checked(LOCAL), exe)
                    fake = scratch / kind / "Test Steam 安装"
                    (fake / PAKS).mkdir(parents=True)
                    candidate, report = gbc.inspect(pak, load_check=kind == "load-check")
                    survey = report["attack_coverage"]
                    self.assertEqual(survey["character_tables"]["rows"], 5944)
                    self.assertEqual(len(survey["character_tables"]["exceptions"]), 15)
                    self.assertEqual(len(survey["shared_table"]["exceptions"]), 47)
                    self.assertEqual(report["member"], member_name)
                    path = gbc.build(config, candidate, kind)
                    gbc.install(config, fake, path, kind)
                    target = gbc.destination(fake, kind)
                    self.assertEqual(digest(target), gbc.PACKAGES_BY_KIND[kind].sha256)
                    body = subprocess.check_output(
                        [REPAK.checked(config), "get", target, gbc.ENTRY],
                        timeout=30,
                    )
                    self.assertEqual(sha(body), gbc.PACKAGES_BY_KIND[kind].binder)
                    self.assertEqual(members(body), reference)
                    changed = [
                        key
                        for key, info in reference.items()
                        if info.read(original) != info.read(body)
                    ]
                    self.assertEqual(changed, [member_name])
                    self.assertEqual(
                        sum(a != b for a, b in zip(original, body, strict=True)), changes
                    )
                    self.assertEqual(Graph(reference[GUARD].read(body)).guard_routes(), routes)
                    gbc.remove(config, fake)
                    self.assertFalse((config / gbc.RECEIPT).exists())
                    self.assertEqual(list((fake / PAKS).iterdir()), [])
