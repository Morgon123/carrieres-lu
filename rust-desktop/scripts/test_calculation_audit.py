"""Run independent tests on the actual Rust calculation module, without Slint.

The normal Windows test command remains authoritative for the complete app.
This temporary harness copies only the engine, data and independent tests,
and checks that Cargo uses only versions/checksums already in Cargo.lock.
"""
from pathlib import Path
import shutil
import subprocess
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[2]
DESKTOP = ROOT / "rust-desktop"


def packages(path):
    with path.open("rb") as stream:
        return {
            (p["name"], p["version"], p.get("source"), p.get("checksum"))
            for p in tomllib.load(stream)["package"]
        }


def main():
    with tempfile.TemporaryDirectory(prefix="carrieres-audit-") as directory:
        root = Path(directory)
        crate = root / "rust-desktop"
        (crate / "src").mkdir(parents=True)
        for src, dst in [
            (ROOT / "data", root / "data"),
            (ROOT / "docs" / "audit-0.2.4", root / "docs" / "audit-0.2.4"),
            (DESKTOP / "tests" / "legal", crate / "tests" / "legal"),
        ]:
            shutil.copytree(src, dst)
        for src in ["src/engine.rs", "tests/legal_audit.rs", "Cargo.lock"]:
            shutil.copy2(DESKTOP / src, crate / src)
        (crate / "src" / "lib.rs").write_text("pub mod engine;\n", encoding="utf-8")
        with (DESKTOP / "Cargo.toml").open("rb") as stream:
            manifest = tomllib.load(stream)
        # Match the production dependency requirements and seed Cargo with
        # the production lock. Cargo can prune unrelated packages.
        dependencies = manifest["dependencies"]
        names = ["anyhow", "chrono", "csv", "serde", "sha2"]
        lines = [
            "[package]",
            f'name = "{manifest["package"]["name"]}"',
            f'version = "{manifest["package"]["version"]}"',
            f'edition = "{manifest["package"]["edition"]}"',
            "",
            "[dependencies]",
        ]
        for name in names:
            value = dependencies[name]
            if isinstance(value, str):
                lines.append(f'{name} = "{value}"')
            else:
                features = ", ".join(f'"{f}"' for f in value.get("features", []))
                lines.append(f'{name} = {{ version = "{value["version"]}", features = [{features}] }}')
        (crate / "Cargo.toml").write_text("\n".join(lines) + "\n", encoding="utf-8")
        subprocess.run(["cargo", "test", "--test", "legal_audit", "--", "--nocapture"],
                       cwd=crate, check=True)
        extra = packages(crate / "Cargo.lock") - packages(DESKTOP / "Cargo.lock")
        if extra:
            raise RuntimeError(f"Unexpected audit dependency versions: {extra}")
        print("Audit dependencies match the production lock.")


if __name__ == "__main__":
    main()
