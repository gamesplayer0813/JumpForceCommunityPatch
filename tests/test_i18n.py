import ast
import contextlib
import io
import os
import re
import string
import unittest
from unittest.mock import patch

from jfcp import i18n
from jfcp.__main__ import language_option, parser
from jfcp.files import ROOT
from jfcp.gbc import PACKAGES_BY_KIND


class LanguageTests(unittest.TestCase):
    def setUp(self):
        token = i18n.ACTIVE.set("en")
        self.addCleanup(i18n.ACTIVE.reset, token)

    def test_all_language_guides_point_to_real_files_and_current_packages(self):
        for lang in i18n.LANGUAGES:
            suffix = "" if lang == "en" else "." + lang
            template = "combat.yml" if lang == "en" else f"combat-{lang}.yml"
            self.assertTrue((ROOT / ".github/ISSUE_TEMPLATE" / template).is_file())
            for name in (
                "README",
                "docs/DEVELOPMENT",
                "docs/BATTLE",
                "docs/GBC",
                "docs/LANGUAGES",
                "docs/MENU",
                "docs/ROADMAP",
            ):
                path = ROOT / f"{name}{suffix}.md"
                text = path.read_text(encoding="utf-8")
                self.assertIn("Windows 11 x64", text, path)
                self.assertNotIn("�", text, path)
                if name == "README":
                    self.assertIn("?template=" + template, text)
                    for token in ("DLC", "Steam", "gamesplayer0813", "OpenAI Codex"):
                        self.assertIn(token, text)
                if name == "docs/GBC":
                    for package in PACKAGES_BY_KIND.values():
                        self.assertIn(package.sha256, text)
                if name == "docs/LANGUAGES":
                    for token in ("text set ja", "text restore", "Language", "zh-Hans", "zh-Hant"):
                        self.assertIn(token, text)
                if name == "docs/MENU":
                    for token in (
                        "Launch-JFCP.cmd",
                        "8523149",
                        "menu build",
                        "menu remove",
                        "avatars.sqlite3",
                        "JFSaveData.dat",
                        "requirements-menu.txt",
                    ):
                        self.assertIn(token, text, path)
                for link in re.findall(r"\]\(([^)]+)\)", text):
                    if not link.startswith("https://"):
                        filename = link.partition("#")[0]
                        self.assertTrue((path.parent / filename).is_file(), f"{path} -> {link}")

    def test_catalog_coverage_and_format_arguments(self):
        required = set()
        for path in (ROOT / "jfcp").glob("*.py"):
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id == "tr"
                    and isinstance(node.args[0], ast.Constant)
                ):
                    required.add(node.args[0].value)

        def fields(value):
            return sorted(f for _, f, _, _ in string.Formatter().parse(value) if f is not None)

        source = i18n.catalog("en")
        self.assertFalse(required - source.keys())
        for language in i18n.LANGUAGES:
            messages = i18n.catalog(language)
            self.assertEqual(set(source), set(messages))
            for key, text in messages.items():
                with self.subTest(language=language, key=key):
                    self.assertTrue(text.strip())
                    self.assertNotIn("�", text)
                    self.assertEqual(fields(source[key]), fields(text))
                    self.assertTrue(text.format(*range(10)))

    def test_cli_help_all_commands_and_errors_are_localized(self):
        for lang, prefix in (
            ("zh-CN", "用法"),
            ("zh-TW", "用法"),
            ("en", "Usage"),
            ("ja", "使い方"),
        ):
            for command in (
                "gbc",
                "battle",
                "asta",
                "offline",
                "menu",
                "intro",
                "setup",
                "doctor",
                "tools",
                "smoke",
                "survey",
                "probe",
                "snapshot",
                "verify",
                "pack",
                "text",
            ):
                args = language_option([command, "--lang", lang, "--help"])
                stdout = io.StringIO()
                with contextlib.redirect_stdout(stdout), self.assertRaises(SystemExit) as exit_code:
                    parser().parse_args(args)
                self.assertEqual(exit_code.exception.code, 0)
                self.assertTrue(
                    stdout.getvalue().startswith(prefix + ": python -m jfcp " + command)
                )
                self.assertIn(i18n.tr("help"), stdout.getvalue())
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr), self.assertRaises(SystemExit) as exit_code:
                parser().parse_args(["bad-command"])
            self.assertEqual(exit_code.exception.code, 2)
            self.assertIn(i18n.tr("invalid_cli", "python -m jfcp"), stderr.getvalue())

    def test_language_selection_is_independent_of_game_language(self):
        with (
            patch.dict(os.environ, {"JFCP_LANG": "zh-Hant"}),
            patch.object(i18n, "system_language", return_value="en"),
        ):
            self.assertEqual(language_option(["doctor"]), ["doctor"])
            self.assertEqual(i18n.ACTIVE.get(), "zh-TW")
            args = language_option(["--lang=ja", "text", "preview", "en"])
            self.assertEqual(i18n.ACTIVE.get(), "ja")
            self.assertEqual(parser().parse_args(args).language, "en")
            self.assertEqual(i18n.select_language("auto"), "en")
            self.assertEqual(i18n.normalize("zh_HK"), "zh-TW")
            self.assertEqual(i18n.normalize("zh-Hans-CN"), "zh-CN")
            self.assertEqual(i18n.normalize("ja_JP"), "ja")
            self.assertIsNone(i18n.normalize("not-supported"))
        for args in (["--lang"], ["--lang=anything"], ["--lang=en", "--lang=ja"]):
            with self.assertRaises(ValueError):
                language_option(args)
