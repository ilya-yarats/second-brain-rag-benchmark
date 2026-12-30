"""Exercise optional asset integrity and template rendering without MLX or a network."""
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from nq_generation import assets


class OptionalAssets(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.name = "g3-smol/tokenizer.json"
        self.path = self.root / self.name
        self.families = ("g3-smol",)
        files = {self.name: (2, hashlib.sha256(b"{}").hexdigest())}
        self.enterContext(patch.dict(assets.FILES, files, clear=True))
        self.download = self.enterContext(patch.object(assets.models, "download"))

    def test_offline_does_not_fetch_or_create_files(self):
        with self.assertRaisesRegex(ValueError, "Missing file"):
            assets.prepare(self.root, self.families)
        self.assertFalse(self.path.parent.exists())
        self.download.assert_not_called()

    def test_only_fetch_missing_files_from_pinned_revision(self):
        assets.prepare(self.root, self.families, check_only=False)
        self.download.assert_called_once_with(self.path, self.name, files=assets.FILES,
                                              revisions=assets.REVISIONS)
        self.path.parent.mkdir()
        self.path.write_bytes(b"{}")
        assets.prepare(self.root, self.families, check_only=False)
        self.path.write_bytes(b"[]")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            assets.prepare(self.root, self.families, check_only=False)
        self.assertEqual(self.download.call_count, 1)
        self.assertEqual(self.path.read_bytes(), b"[]")

    def test_no_unexpected_assets_or_symlinks(self):
        self.path.parent.mkdir()
        (self.path.parent / "other.py").touch()
        with self.assertRaisesRegex(ValueError, "Unexpected asset"):
            assets.prepare(self.root, self.families, check_only=False)
        (self.root / "g3-7b").symlink_to(self.path.parent)
        with self.assertRaisesRegex(ValueError, "symlink"):
            assets.prepare(self.root, ("g3-7b",), check_only=False)
        with self.assertRaisesRegex(ValueError, "optional"):
            assets.prepare(self.root, ("../outside",), check_only=False)
        self.download.assert_not_called()


class PromptRendering(unittest.TestCase):
    def test_qwen_families_keep_native_template(self):
        for family in ("reader", "reader3", "g3-7b"):
            tokenizer = Mock()
            tokenizer.apply_chat_template.return_value = "prompt"
            self.assertEqual(assets.render_prompt(tokenizer, [], family), "prompt")
            tokenizer.apply_chat_template.assert_called_once_with(
                [], tokenize=False, add_generation_prompt=True, enable_thinking=False)

    def test_smol_fixes_only_clock_and_requires_non_thinking_output(self):
        template = '{% set today = strftime_now("%d %B %Y") %}'
        tokenizer = Mock(chat_template=template)
        prompt = ("Today Date: 30 December 2026\nReasoning Mode: /no_think\n<|im_end|>\n"
                  "<|im_start|>assistant\n<think>\n\n</think>\n")
        tokenizer.apply_chat_template.return_value = prompt
        self.assertEqual(assets.render_prompt(tokenizer, [], "g3-smol"), prompt)
        tokenizer.apply_chat_template.assert_called_once_with(
            [], tokenize=False, add_generation_prompt=True, enable_thinking=False,
            chat_template='{% set today = "30 December 2026" %}')
        self.assertEqual(tokenizer.chat_template, template)
        for bad in (prompt.replace("/no_think", "/think"), prompt.replace("2026", "2027"),
                    prompt.removesuffix("</think>\n")):
            tokenizer.apply_chat_template.return_value = bad
            with self.assertRaisesRegex(ValueError, "reasoning mode"):
                assets.render_prompt(tokenizer, [], "g3-smol")
        tokenizer.chat_template = template * 2
        with self.assertRaisesRegex(ValueError, "template clock"):
            assets.render_prompt(tokenizer, [], "g3-smol")
