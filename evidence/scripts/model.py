"""Stage the quantized MiniLM and ONNX Runtime Web under web/model (Python 3.11+)."""
import hashlib
import io
import tarfile
from pathlib import Path
from urllib.request import urlopen

WEB = Path(__file__).resolve().parents[1] / "web" / "model"
XENOVA = "https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/751bff37182d3f1213fa05d7196b954e230abad9/"
ORT = "https://raw.githubusercontent.com/microsoft/onnxruntime/v1.22.0/"
RUNTIME = "https://registry.npmjs.org/onnxruntime-web/-/onnxruntime-web-1.22.0.tgz"
NOTICES = """English sentence embeddings
sentence-transformers/all-MiniLM-L6-v2, Apache License 2.0
https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2
Quantized ONNX conversion and vocabulary by Xenova, Apache License 2.0
https://huggingface.co/Xenova/all-MiniLM-L6-v2/tree/751bff37182d3f1213fa05d7196b954e230abad9
The model is split into four files and reassembled byte for byte at load time.
See Apache-2.0.txt for the license. The application implements its own English
tokenization, mean pooling and L2 normalization.

ONNX Runtime Web 1.22.0
Copyright (c) Microsoft Corporation
https://github.com/microsoft/onnxruntime/tree/v1.22.0
https://www.npmjs.com/package/onnxruntime-web/v/1.22.0
Distributed with onnxruntime-LICENSE.txt and onnxruntime-ThirdPartyNotices.txt.
Only source map references are omitted from the WASM JavaScript entry.
"""


def download(url, digest):
    with urlopen(url, timeout=90) as response:
        data = response.read(30_000_000)
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"Digest mismatch for {url}")
    return data


def main():
    model = download(XENOVA + "onnx/model_quantized.onnx",
                     "afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1")
    package = download(RUNTIME, "e293551f9d36d003e293d0f2937fee7b3dfdcef76d71d1449b55e2d4157c7aea")
    assets = {
        "NOTICE.txt": NOTICES.encode(),
        "Apache-2.0.txt": download("https://www.apache.org/licenses/LICENSE-2.0.txt",
                                   "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"),
        "onnxruntime-LICENSE.txt": download(ORT + "LICENSE",
                                            "2f07c72751aed99790b8a4869cf2311df85a860b22ded05fa22803587a48922c"),
        "onnxruntime-ThirdPartyNotices.txt": download(ORT + "ThirdPartyNotices.txt",
                                                      "e9e90971a8e75a9a8ac0c6412e29c1202d079998389915aa485f46c816c3b4cc"),
        "vocab.txt": download(XENOVA + "vocab.txt",
                              "07eced375cec144d27c900241f3e339478dec958f92fddbc551f295c992038a3"),
    }
    with tarfile.open(fileobj=io.BytesIO(package), mode="r:gz") as archive:
        for filename in ("ort.wasm.min.mjs", "ort-wasm-simd-threaded.mjs", "ort-wasm-simd-threaded.wasm"):
            contents = archive.extractfile("package/dist/" + filename).read()
            if filename == "ort.wasm.min.mjs":
                contents = contents.partition(b"//# sourceMappingURL=")[0]
            assets[filename] = contents
    part_size = 6_000_000
    for i, start in enumerate(range(0, len(model), part_size)):
        assets[f"minilm-{i}.bin"] = model[start:start + part_size]
    WEB.mkdir(parents=True, exist_ok=True)
    for filename, data in assets.items():
        (WEB / filename).write_bytes(data)
    print(f"Staged {len(assets)} assets, {sum(map(len, assets.values())):,} bytes")


if __name__ == "__main__":
    main()
