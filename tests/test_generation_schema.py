"""Use NQ_MODELS=<local cache> to include both pinned MLX tokenizers, no weights."""
import json
import os
import unittest
from pathlib import Path

from nq_generation.schema import _advance, make_processor


class Grammar(unittest.TestCase):
    def test_arbitrary_splits(self):
        for answer in ('\\"/☃', 'x\b\f\n\r\t', 'α中🪁', 'x\u0000', '\u3000a', '","source":6}'):
            for ascii_only in (False, True):
                raw = json.dumps(dict(answer=answer, source=5), ensure_ascii=ascii_only,
                                 separators=(",", ":")).encode()
                state = "start"
                for b in raw:
                    self.assertNotIn(state, (None, "done"))
                    state = _advance(state, bytes([b]))
                self.assertEqual(state, "done")
        self.assertEqual(_advance("start", br'{"answer":"\/\uD8FF\udC00","source":2}'), "done")
        self.assertEqual(_advance("start", b'{"answer":null,"source":null}'), "done")

    def test_invalid_structure_and_values(self):
        for raw in [b'{"answer":true', b'{"answer":null,"source":1',
                    b'{"answer":"a","answer":', b'{"answer":null,"source":null}x']:
            self.assertIsNone(_advance("start", raw), raw)
        for source in ("0", "6", "-1", "01", "11", "2.0", "true", "null", '"3"', '2,"x":4'):
            raw = '{"answer":"x","source":' + source + "}"
            self.assertIsNone(_advance("start", raw.encode()), raw)

    def test_blank_and_invalid_character_sequences(self):
        for raw in [b"", br" \n\r\t\f ", br"\u00A0\u200a", "\u3000\u2002".encode(),
                    b"\n", b"\0", br"\x41", br"\u12", br"\u12gh", br"\uDC00", br"\uD800",
                    br"\uD800\uA500", b"\xff", b"\x90", b"\xc0\xaf", b"\xe0\x9f\x80",
                    b"\xed\xa0\x80", b"\xf0\x8f\xbf\xbf", b"\xf4\x90\x80\x80", b"\xe2\x98"]:
            self.assertIsNone(_advance("empty", raw + b'"'), raw)


@unittest.skipUnless(os.environ.get("NQ_MODELS"), "Set NQ_MODELS for local tokenizer checks")
class QwenMasks(unittest.TestCase):
    def test_both_tokenizers(self):
        from mlx_lm.tokenizer_utils import load
        from models import FILES, verify

        root = Path(os.environ["NQ_MODELS"]).resolve()
        for family in ("reader", "reader3"):
            with self.subTest(family=family):
                for name in FILES:
                    if name.startswith(family + "/") and "safetensors" not in name:
                        verify(root / name, name)
                config = json.loads((root / family / "config.json").read_text())
                tok = load(root / family, {"local_files_only": True}, config["eos_token_id"])
                self.check_streams(tok, config["vocab_size"])

    def check_streams(self, tok, width):
        import mlx.core as mx

        eos = tok.eos_token_id
        logits = mx.full((1, width), -2.5, dtype=mx.bfloat16)

        def walk(prefix):
            processor = make_processor(tok)
            history = [eos]  # Prompt tail is not generated text.
            out = processor(mx.array(history), logits)
            for i in tok.encode(prefix):
                self.assertEqual(out[0, i].item(), -2.5)
                self.assertEqual(out[0, eos].item(), -float("inf"))
                history.append(i)
                out = processor(mx.array(history), logits)
            return out, processor, history

        # A snowman spans two tokens. Quotes and field separators can merge.
        self.assertGreater(len(tok.encode(" ☃")), 1)
        for raw in [r'{"answer":"Qến ☃\"\\","source":1}', r'{"answer":null,"source":null}',
                    r'{"answer":"\ud834\udd1e","source":5}']:
            out, processor, history = walk(raw)
            self.assertEqual(out.dtype, logits.dtype)
            self.assertEqual(mx.sum(mx.isfinite(out)).item(), 1)
            self.assertEqual(out[0, eos].item(), -2.5)
            extra = processor(mx.array(history + [eos]), logits)
            self.assertTrue(mx.array_equal(out, extra).item())

        out, _, _ = walk('{"answer":')
        for start in ('"', 'null'):
            self.assertEqual(out[0, tok.encode(start)[0]].item(), -2.5)
        out, _, _ = walk('{"answer":"x","source":')
        self.assertEqual(mx.sum(mx.isfinite(out)).item(), 5)
        for digit in "12345":
            self.assertEqual(out[0, tok.encode(digit)[0]].item(), -2.5)
        out, _, _ = walk('{"answer":"x')
        self.assertFalse(mx.any(mx.isfinite(out[0, tok.vocab_size:])).item())
        for bad in (-1, eos, width - 1, width, tok.encode("0")[0]):
            _, processor, history = walk('{"answer":"x","source":')
            with self.assertRaises(ValueError):
                processor(mx.array(history + [bad]), logits)
