from __future__ import annotations

import shutil
import subprocess
import sys
import tomllib
from collections.abc import Sequence
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, cast

from bindershift import __version__

ROOT = Path(__file__).resolve().parents[1]


def run(command: Sequence[str], *, cwd: Path = ROOT) -> None:
    print(f"> {subprocess.list2cmdline(list(command))}", flush=True)
    subprocess.run(command, cwd=cwd, check=True)


def project_version() -> str:
    with (ROOT / "pyproject.toml").open("rb") as stream:
        document = tomllib.load(stream)
    project = cast(dict[str, Any], document["project"])
    return cast(str, project["version"])


def venv_python(environment: Path) -> Path:
    if sys.platform == "win32":
        return environment / "Scripts" / "python.exe"
    return environment / "bin" / "python"


def main() -> int:
    uv = shutil.which("uv")
    if uv is None:
        raise SystemExit("uv is required: https://docs.astral.sh/uv/")
    version = project_version()
    if version != __version__:
        raise SystemExit(
            f"version mismatch: pyproject.toml has {version}, package has {__version__}"
        )

    run(["ruff", "format", "--check", "src", "tests", "scripts"])
    run(["ruff", "check", "src", "tests", "scripts"])
    run(["mypy", "src", "tests", "scripts"])
    run(
        [
            "pytest",
            "--cov=bindershift",
            "--cov-branch",
            "--cov-report=term-missing",
            "-q",
        ]
    )

    with TemporaryDirectory(prefix="bindershift-verify-") as temporary:
        workspace = Path(temporary)
        package_dir = workspace / "packages"
        run(
            [
                sys.executable,
                "-m",
                "build",
                "--no-isolation",
                "--outdir",
                str(package_dir),
            ]
        )

        wheel = package_dir / f"bindershift-{version}-py3-none-any.whl"
        source = package_dir / f"bindershift-{version}.tar.gz"
        if not wheel.is_file() or not source.is_file():
            raise SystemExit("build did not produce the expected wheel and source archive")

        dist = ROOT / "dist"
        dist.mkdir(exist_ok=True)
        for pattern in ("bindershift-*.whl", "bindershift-*.tar.gz"):
            for old_package in dist.glob(pattern):
                old_package.unlink()
        shutil.copy2(wheel, dist / wheel.name)
        shutil.copy2(source, dist / source.name)

        environment = workspace / "venv"
        run([uv, "venv", "--python", sys.executable, str(environment)])
        python = venv_python(environment)
        run([uv, "pip", "install", "--python", str(python), str(wheel)])
        run(
            [
                str(python),
                "-c",
                f"import bindershift; assert bindershift.__version__ == '{version}'",
            ]
        )
        run([str(python), "-m", "bindershift", "--help"])
        output = workspace / "installed-demo"
        run(
            [
                str(python),
                "-m",
                "bindershift",
                "plan",
                str(ROOT / "examples" / "collection-before.csv"),
                "--config",
                str(ROOT / "examples" / "binder.toml"),
                "--out",
                str(output),
            ]
        )
        if {path.name for path in output.iterdir()} != {
            "layout.json",
            "moves.csv",
            "report.html",
        }:
            raise SystemExit("installed wheel did not produce the expected output set")

    print(f"BINDERSHIFT_VERIFY=PASS version={version} coverage>=95%")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
