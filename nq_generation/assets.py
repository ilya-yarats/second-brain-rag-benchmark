"""Fetch or verify the two optional Series 2 generation models."""
import argparse
from pathlib import Path

import models

# Both pinned MLX model cards specify Apache-2.0. Keep the weights local.
REVISIONS = {
    "g3-smol": ("mlx-community/SmolLM3-3B-4bit", "d3a7e0594d6642dbcfb7d149bed8b0bdf49f95ce"),
    "g3-7b": ("mlx-community/Qwen2.5-7B-Instruct-4bit", "c26a38f6a37d0a51b4e9a1eb3026530fa35d9fed"),
}

# Byte count and SHA-256. LFS digests are published by the pinned repositories.
# Other SHA-256 values were computed locally after matching the Git blob IDs.
FILES = {
    "g3-smol/chat_template.jinja": (5499, "0dab472abbdc499c8d82acae3ad6e8404f672d2d50d9df582181daf062f66eb7"),
    "g3-smol/config.json": (2394, "6d0046fc9fc07c74601b25107b8ff96077dc9c63941492f2856743eabc2a3d99"),
    "g3-smol/generation_config.json": (182, "3458d62b3f9654f4bbe285223b0f4e5a1e67cae61c92bb6aeaadf04468bf9e01"),
    "g3-smol/model.safetensors": (1730051993, "d501e6193d7eb84e10d3c377007d1fc4b4b2fa08799dd10fa4f6a75033334a70"),
    "g3-smol/model.safetensors.index.json": (58800, "64148ac05ad909f2fc69ec126ef9efe38545512a41914bdba17d1dc29437c19d"),
    "g3-smol/special_tokens_map.json": (289, "12403efb970f069ba62ddf3b66166a27254be4a198166b61ad1ee604bd3a4515"),
    "g3-smol/tokenizer.json": (17208819, "7b6a500b662a34eb3f0374db856ba4ad7de4c81040571d78dc0d357238930005"),
    "g3-smol/tokenizer_config.json": (50387, "59a64b39f05ee0acf7479bbccf99a44d9e481c1a4a494eb03838ae3c35eb29be"),
    "g3-7b/added_tokens.json": (605, "58b54bbe36fc752f79a24a271ef66a0a0830054b4dfad94bde757d851968060b"),
    "g3-7b/config.json": (787, "1661a349986919d13820d3981623776138d50783d13e247cdc5b075a22b62698"),
    "g3-7b/merges.txt": (1671853, "8831e4f1a044471340f7c0a83d7bd71306a5b867e95fd870f74d0c5308a904d5"),
    "g3-7b/model.safetensors": (4284346255, "86110f368236b53cf4c2336f991a85703b17bcc60bb75f292b4002ec0219f071"),
    "g3-7b/model.safetensors.index.json": (51711, "23cd562592dd96686d2e799eb02e4b578a4038b6045eaefe860d270cc060e24f"),
    "g3-7b/special_tokens_map.json": (613, "76862e765266b85aa9459767e33cbaf13970f327a0e88d1c65846c2ddd3a1ecd"),
    "g3-7b/tokenizer.json": (7031673, "a8506e7111b80c6d8635951a02eab0f4e1a8e4e5772da83846579e97b16f61bf"),
    "g3-7b/tokenizer_config.json": (7280, "4921d4cbae33349a9cb3b2ad3a7622efdea10a5d208c9f333c77b154aa714888"),
    "g3-7b/vocab.json": (2776833, "ca10d7e9fb3ed18575dd1e277a2579c16d108e32f27439684afa0e10b1440910"),
}


def prepare(root, families, check_only=True):
    """Use the benchmark's verified, atomic download only on explicit opt-in."""
    families = tuple(families)
    if not families or not set(families) <= REVISIONS.keys():
        raise ValueError("Select an optional generation model")
    if root.is_symlink():
        raise ValueError("Unexpected symlink for model cache")
    for family in families:
        folder = root / family
        if folder.is_symlink():
            raise ValueError(f"Unexpected symlink for {family}")
        if folder.exists():
            for path in folder.iterdir():
                if path.is_symlink() or not path.is_file() or path.relative_to(root).as_posix() not in FILES:
                    raise ValueError(f"Unexpected asset in {family}. Use a dedicated cache.")
    for name in FILES:
        if name.split("/", 1)[0] in families:
            path = root / name
            if check_only or path.exists():
                models.verify(path, name, files=FILES)
            else:
                models.download(path, name, files=FILES, revisions=REVISIONS)


# SmolLM3 reads the wall clock in its native template. Freeze it to the date
# observed on the first development prompt, independent of locale and rerun day.
SMOL_DATE = "30 December 2026"


def render_prompt(tokenizer, messages, family):
    """Render one native chat prompt. Keep SmolLM3 in non-thinking mode."""
    options = dict(tokenize=False, add_generation_prompt=True, enable_thinking=False)
    if family == "g3-smol":
        template = tokenizer.chat_template
        clock = 'strftime_now("%d %B %Y")'
        if not isinstance(template, str) or template.count(clock) != 1:
            raise ValueError("Unexpected SmolLM3 template clock")
        options["chat_template"] = template.replace(clock, f'"{SMOL_DATE}"')
    elif family not in ("reader", "reader3", "g3-7b"):
        raise ValueError("Unknown generation model")
    prompt = tokenizer.apply_chat_template(messages, **options)
    if family == "g3-smol":
        mode = f"Today Date: {SMOL_DATE}\nReasoning Mode: /no_think\n"
        if (mode not in prompt.partition("<|im_end|>")[0]
                or not prompt.endswith("<|im_start|>assistant\n<think>\n\n</think>\n")):
            raise ValueError("Unexpected SmolLM3 date or reasoning mode")
    return prompt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", required=True, type=Path, help="Dedicated cache directory")
    parser.add_argument("--family", choices=REVISIONS, help="Select a single optional model")
    parser.add_argument("--check-only", action="store_true", help="Verify offline without writes")
    args = parser.parse_args()
    families = (args.family,) if args.family else tuple(REVISIONS)
    try:
        prepare(args.models.expanduser(), families, args.check_only)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
    print("Verified", ", ".join(families))


if __name__ == "__main__":
    main()
