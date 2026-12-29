"""Fetch pinned model assets, or verify an existing cache entirely offline."""

import argparse
import hashlib
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import HTTPRedirectHandler, build_opener

REVISIONS = {
    "reader3": ("mlx-community/Qwen2.5-3B-Instruct-4bit", "4f83f8f146fdf28b512a06562b671d7af4fab457"),
    "dense": ("sentence-transformers/all-MiniLM-L6-v2", "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"),
    "reader": ("mlx-community/Qwen2.5-1.5B-Instruct-4bit", "8b403126fc14f14cfc99bb4cfa72ecbc129ea677"),
}

# Relative path -> byte count and SHA-256 of the benchmark input.
FILES = {
    "dense/onnx/model.onnx": (90405214, "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452"),
    "dense/tokenizer.json": (466247, "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037"),
    "reader/added_tokens.json": (605, "58b54bbe36fc752f79a24a271ef66a0a0830054b4dfad94bde757d851968060b"),
    "reader/config.json": (784, "636d3e2a15e8914b8cf82b05cc2288a811f9bd93c3bf1afc00cab701a70b47c0"),
    "reader/merges.txt": (1671853, "8831e4f1a044471340f7c0a83d7bd71306a5b867e95fd870f74d0c5308a904d5"),
    "reader/model.safetensors": (868628559, "0979f33d1bc58afcf696d13f57977644e7b11a6f0eec3e631d8e9463d18c0717"),
    "reader/model.safetensors.index.json": (51569, "6b98634d5044f0e2ad45228a374f8445904e571f1082392d08a6ce54f5d517ca"),
    "reader/special_tokens_map.json": (613, "76862e765266b85aa9459767e33cbaf13970f327a0e88d1c65846c2ddd3a1ecd"),
    "reader/tokenizer.json": (7031673, "a8506e7111b80c6d8635951a02eab0f4e1a8e4e5772da83846579e97b16f61bf"),
    "reader/tokenizer_config.json": (7308, "f7c61e32b7a17d19bf8e7037dcb74079a833e53ea9801f24008cac68458f03b7"),
    "reader/vocab.json": (2776833, "ca10d7e9fb3ed18575dd1e277a2579c16d108e32f27439684afa0e10b1440910"),
}


# The two readers share tokenizer assets. Keep the larger model opt-in.
FILES.update({name.replace("reader/", "reader3/"): spec for name, spec in FILES.items()
              if name.startswith("reader/")})
FILES.update({
    "reader3/config.json": (785, "ceb97c46fe17f523ac42c0f0254fd18d9589f8725f0bbbe0bef541f8ef84547a"),
    "reader3/model.safetensors": (1736293090, "f212cf6fb9923281a09c135e05d43a052ee5ef7121f5b1dc0b0fb2de80f97cfd"),
    "reader3/model.safetensors.index.json": (66290, "7edb73f1af3c860b1344ece4abe04b258246afdfeba4cb39d3b84a0459890bee"),
})


class SecureRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not newurl.startswith("https://"):
            raise OSError("Refused insecure redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def verify(path, name, *, files=FILES):
    size, expected = files[name]
    if not path.is_file() or path.stat().st_size != size:
        raise ValueError(f"Missing file or incorrect size for {name}")
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != expected:
            raise ValueError(f"SHA-256 mismatch for {name}")


def download(path, name, *, files=FILES, revisions=REVISIONS):
    family, filename = name.split("/", 1)
    repo, revision = revisions[family]
    url = f"https://huggingface.co/{repo}/resolve/{revision}/{filename}"
    path.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {name}", flush=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as out:
        tmp = Path(out.name)
        try:
            with build_opener(SecureRedirect).open(url, timeout=120) as response:
                while block := response.read(1024 * 1024):
                    if out.tell() + len(block) > files[name][0]:
                        raise ValueError(f"Oversized download for {name}")
                    out.write(block)
            out.flush()
            verify(tmp, name, files=files)
            path.hardlink_to(tmp)  # Atomic install without overwriting an existing file.
        finally:
            tmp.unlink(missing_ok=True)


def prepare(root, families, check_only):
    for family in families:
        folder = root / family
        if folder.is_symlink():
            raise ValueError(f"Unexpected symlink for {family}")
        for item in folder.rglob("*"):
            if item.is_symlink() or (not item.is_dir() and item.relative_to(root).as_posix() not in FILES):
                raise ValueError(f"Unexpected asset in {family}. Use a dedicated cache.")
    for name in FILES:
        if name.split("/", 1)[0] not in families:
            continue
        path = root / name
        if not check_only and not path.exists():
            download(path, name)
        else:
            verify(path, name)
        print(f"Verified {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, required=True, help="Dedicated cache directory")
    parser.add_argument("--check-only", action="store_true", help="Verify without network or writes")
    parser.add_argument("--readers-only", action="store_true",
                        help="Experiment 3 only, fetch or verify both readers and skip MiniLM")
    args = parser.parse_args()
    root = args.models.expanduser().resolve()
    try:
        prepare(root, ("reader", "reader3") if args.readers_only else ("dense", "reader"),
                args.check_only)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"{exc}\n")


if __name__ == "__main__":
    main()
