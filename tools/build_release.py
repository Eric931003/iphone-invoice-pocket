#!/usr/bin/env python3
import argparse
import hashlib
import json
import shutil
import zipfile
from pathlib import Path


SHORTCUTS = ["票夹.shortcut", "票夹月结.shortcut"]
DOCUMENTS = ["README.md", "PRIVACY.md", "KNOWN_LIMITATIONS.md", "INSTALL.md"]
ZIP_DATE_TIME = (1980, 1, 1, 0, 0, 0)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_release(version, signed_dir, docs_dir, output):
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f"release output must be empty: {output}")
    output.mkdir(parents=True, exist_ok=True)

    sources = [(signed_dir / name, name) for name in SHORTCUTS]
    sources += [(docs_dir / name, name) for name in DOCUMENTS]
    for source, _ in sources:
        if not source.is_file() or source.stat().st_size == 0:
            raise FileNotFoundError(source)

    emitted = []
    for source, name in sources:
        destination = output / name
        shutil.copyfile(source, destination)
        emitted.append(
            {
                "name": name,
                "sha256": digest(destination),
                "bytes": destination.stat().st_size,
            }
        )

    manifest = {
        "schema_version": 1,
        "version": version,
        "verified_device": "iPhone 17 Pro",
        "verified_os": "iOS 26.4.1",
        "files": emitted,
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (output / "SHA256SUMS").write_text(
        "".join(f"{item['sha256']}  {item['name']}\n" for item in emitted),
        encoding="utf-8",
    )

    archive_path = output / f"票夹-v{version}.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        for _, name in sources:
            info = zipfile.ZipInfo(name, ZIP_DATE_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            archive.writestr(info, (output / name).read_bytes())
    return archive_path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", required=True)
    parser.add_argument("--signed-dir", type=Path, required=True)
    parser.add_argument("--docs-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(build_release(args.version, args.signed_dir, args.docs_dir, args.output))


if __name__ == "__main__":
    main()
