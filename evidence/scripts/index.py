"""Rebuild web/sources.json from two pinned, public MIT-licensed repositories.

By default fetch only the files below. For an offline build, pass --root DIR
containing a checkout of each named repository. --check verifies the saved
artifact without writing it. No checkout or downloaded code is executed.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
from pathlib import Path
import re
from urllib.request import urlopen


APPLE = "apple-contacts-audit"
BRAIN = "building-a-second-brain"
REVS = {
    APPLE: "e42050ce4ac581ce38593efcb0cedca829916cba",
    BRAIN: "a7b49faf051ff9d1cae6395985baf191b19a35bd",
}
PREFIX = ".agents/skills/apple-contacts-audit/"
CODE = PREFIX + "scripts/"
DEST = Path(__file__).resolve().parents[1] / "web" / "sources.json"

# SHA-256 covers every byte of the original file, including unselected material.
# Select whole Python functions by line or a specific inclusive line range.
# Documentation headings use the original section titles where possible.
FILES = {
    (APPLE, CODE + "contacts_mcp.py"): (
        "9956ce5928dff8311aec9ab1c4165b0f0a5d2b39b73269f8bf8d67d4c7d89c31",
        [
            (39, 49, "SCHEMAS · contacts_open"), (50, 59, "SCHEMAS · contacts_compare"),
            (60, 68, "SCHEMAS · contacts_book_plan"),
            (69, 78, "SCHEMAS · contacts_cloud_apply"), (80, 87, "ROUTES"),
            91, 108, 121, (135, 149), (150, 163), 167, 172, (177, 188),
            (189, 196), (197, 212), (213, 227), 236, (253, 269), (270, 281),
            (282, 293), (296, 313), (314, 329),
        ],
    ),
    (APPLE, CODE + "icloud_contacts.py"): (
        "01f51c840c74ff1d43270bfd278ce9c127196875acce30f074a5ec1285888aaa",
        [
            62, 68, 74, 84, 104, 111, 119, 166, 186, 212, 218, 226, 322, 333,
            (343, 352), (353, 361), 363, 376, 387, (404, 417), (418, 431),
            433, 442, 447, 453, (461, 477), (478, 490), (492, 503), (504, 516),
            518, 523, 530,
        ],
    ),
    (APPLE, CODE + "review_server.py"): (
        "3c2e494a725e0fc26e74bb57e4598bde426aee2859c33b6825abbbbfc6dea039",
        [
            158, 170, 180, (191, 205), (206, 222), (259, 268), (269, 280),
            439, 480, (489, 495), (496, 511),
        ],
    ),
    (APPLE, CODE + "local_book.py"): (
        "213fde3b02b9955a29e34e3859f973d0626819d5f3999158806570a2d00237c1",
        [16, 32, 90, 97, (102, 119), (120, 131), (132, 147), (149, 167), (168, 180)],
    ),
    (APPLE, CODE + "merge_cards.py"): (
        "c39f9a417b01ed5077ff31f250de5f59d1e2e1e4fe63cf6820e094cb10b67c5f",
        [
            51, (70, 91), (93, 106), 113, 123, 135, 145, 152, 173, 185,
            199, 216, (232, 245), (246, 259), (262, 272), (274, 285), (286, 296),
            299, 316, 331, (347, 368), (369, 381),
        ],
    ),
    (APPLE, CODE + "review_fields.py"): (
        "277fcab2a36de55d131dfe3836720a5dd8f73bed04cf81e10ad6d9b6ff484145",
        [14, 21, 28, 91, (107, 122), (123, 131), 134, 149],
    ),
    (APPLE, CODE + "review_queue.py"): (
        "899d062fef5e673451a35f841ec702c84be1b805172279094557ce0b62ceb193",
        [19, (42, 56), (57, 66), 69, 79],
    ),
    (APPLE, CODE + "audit_vcards.py"): (
        "caeb2145340be4cd0f47f0a3ec583c81fd996461b1f926af4154fe46e51436e0",
        [48, (65, 80), (81, 90), (93, 105), (106, 124), 143, 156, 226, 361],
    ),
    (APPLE, "README.md"): (
        "48f8cd99435d36f0d6da5dbb29d61bdfea4a287a944acb6b83886fc495ab01fa",
        [(1, 5, "Apple Contacts Audit")],
    ),
    (APPLE, PREFIX + "references/review-and-apply.md"): (
        "02a1e1ca1d1e9ac4aad31d23ab87090c80deca2b708fa9186dff489cbd22554a",
        [
            (17, 17, "Browser review"), (23, 23, "Browser review"),
            (43, 48, "Local MCP tools"), (49, 51, "Local MCP tools"),
            (52, 54, "Local MCP tools"), (55, 60, "Local MCP tools"),
            (68, 68, "iCloud setup and scope"), (70, 70, "iCloud setup and scope"),
            (84, 84, "Receipts and recovery"),
        ],
    ),
    (BRAIN, ".github/workflows/ci.yml"): (
        "26de0cbd77e25bb93e0b6043f0ac5468cad0a71f39feab9a2a3269481854fabe",
        [(1, 9, "CI · permissions"), (11, 30, "CI · verify")],
    ),
    (BRAIN, "tools/build_release.py"): (
        "1bb9378f5f1516f665ed44c59ca04241d6a978b57d94456bf679cfe5fb29bea9",
        [
            27, 41, 56, 75, 86, 105, (126, 139), (141, 155), (157, 177),
            (179, 189), (191, 201), 204, 209,
        ],
    ),
    (BRAIN, "tools/validate.py"): (
        "8574410fabb9120e49f6ebdc2c73ad09f51a61721709cd0add592ec49f720861",
        [
            32, 53, 71, (85, 106), (107, 124), (127, 139), (141, 152), (154, 168),
            (169, 182), (183, 199), (201, 215), (216, 227), 230, (239, 253),
            (254, 262), (265, 285), (286, 302), 305, 335,
        ],
    ),
    (BRAIN, "ARCHITECTURE.md"): (
        "8d1998608e31548d4bbefb8e861198c63e85fe3f94b84a7bd03dfce7d6a0e4be",
        [
            (25, 32, "Canonical-data principle"), (128, 137, "READ"),
            (139, 147, "QUERY"), (149, 159, "WRITE"), (161, 170, "INGEST"),
            (172, 182, "LINT"),
        ],
    ),
    (BRAIN, "README.md"): (
        "136d0c573f22a988a501101471b8e51d129a85b18d80ebe752de471dd6789161",
        [(15, 22, "Choose a profile"), (47, 56, "Design commitments")],
    ),
}


def read_pinned(root, repo, path, digest):
    if root:
        data = (root / repo / path).read_bytes()
    else:
        url = f"https://raw.githubusercontent.com/ilya-yarats/{repo}/{REVS[repo]}/{path}"
        with urlopen(url, timeout=30) as response:
            data = response.read(1_000_000)
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"SHA-256 mismatch in {repo}/{path} at {REVS[repo]}")
    return data.decode("utf-8")


def functions(source):
    # Only top-level functions and direct methods, avoiding nested closure names.
    for node in ast.parse(source).body:
        if isinstance(node, ast.FunctionDef):
            yield node.lineno, node.end_lineno, node.name
        if isinstance(node, ast.ClassDef):
            for child in node.body:
                if isinstance(child, ast.FunctionDef):
                    yield child.lineno, child.end_lineno, f"{node.name}.{child.name}"


def span(selection, symbols):
    if isinstance(selection, int):
        return next(s for s in symbols if s[0] == selection)
    if len(selection) == 3:
        return selection
    start, end = selection
    name = next(name for a, b, name in symbols if a <= start <= end <= b)
    return start, end, name


def build(root):
    for (repo, path), (digest, selected) in FILES.items():
        source = read_pinned(root, repo, path, digest)
        symbols = list(functions(source)) if path.endswith(".py") else []
        lines = source.split("\n")
        previous = 0
        for selection in selected:
            start, end, title = span(selection, symbols)
            if not previous < start <= end <= len(lines) or end - start >= 22:
                raise ValueError(f"Invalid line range for {repo}/{path} {start}–{end}")
            previous = end
            text = "\n".join(lines[start - 1:end])
            if not text.strip() or re.search(
                r"(?i)\b(?:synthetic|fixture|fictional|example|demo|trial|password)\b|"
                r"\b[\w.+-]+@[\w.-]+\.[a-z]+\b|/Users/|/home/|https?://[a-z]",
                text,
            ):
                raise ValueError(f"Review excerpt at {repo}/{path} {start}–{end}")
            yield dict(repo=repo, rev=REVS[repo], path=path, start=start,
                       end=end, title=title, text=text)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, help="Local parent directory of both pinned repositories")
    parser.add_argument("--check", action="store_true", help="Fail if the saved JSON differs")
    args = parser.parse_args()
    rows = list(build(args.root))
    raw = (json.dumps(rows, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
    if args.check:
        if DEST.read_bytes() != raw:
            raise SystemExit("sources.json differs from the selected public source lines")
    else:
        DEST.write_bytes(raw)
    print(f"{len(rows)} excerpts from {len(FILES)} files, SHA-256 {hashlib.sha256(raw).hexdigest()}")


if __name__ == "__main__":
    main()
