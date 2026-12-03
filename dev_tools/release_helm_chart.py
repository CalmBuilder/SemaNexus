"""
 @Time    : 2026/12/02 11:44
 @Author  : zhanglp8181
 @File    : release_helm_chart.py
 @Software: PyCharm
 SPDX-License-Identifier: Apache-2.0

Package the SemaNexus chart and optionally publish it to a configured registry.

The OCI chart repository and image registry are explicit inputs. A private staged
copy of the chart is updated to the selected image registry and version before
packaging; the source chart remains unchanged. Use --dry-run to package without
publishing.
"""

from __future__ import annotations

import argparse
import pathlib
import re
import shutil
import subprocess
import sys

import yaml

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
DIST_DIR = REPO_ROOT / "dist"
# values.yaml key -> the image release-docker.yml publishes for it.
CHART_IMAGES = {
    "backend": "semanexus/server",
    "ingestion": "semanexus/server",
    "frontend": "semanexus/web",
}


def _check_images(values: dict, registry: str, app_version: str) -> list[str]:
    errors = []
    for key, image in CHART_IMAGES.items():
        got = values.get(key, {}).get("image", {})
        want_repo = f"{registry}/{image}"
        if got.get("repository") != want_repo:
            errors.append(
                f"{key}.image.repository is {got.get('repository')!r}, "
                f"expected {want_repo!r}"
            )
        # Compared uncoerced: an unquoted `tag: 1.0` is the float 1.0, which
        # Helm renders as `:1` -- a tag that was never pushed.
        if got.get("tag") != app_version:
            errors.append(
                f"{key}.image.tag is {got.get('tag')!r}, expected {app_version!r}"
                " (quoted)"
            )
    return errors


def _stage(
    chart_dir: pathlib.Path,
    name: str,
    version: str,
    app_version: str,
    image_registry: str,
) -> pathlib.Path:
    staged = DIST_DIR / name
    shutil.rmtree(staged, ignore_errors=True)
    shutil.copytree(chart_dir, staged)
    sha = subprocess.check_output(
        ["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT, text=True
    )
    (staged / ".gitsha").write_text(sha)

    chart_yaml = staged / "Chart.yaml"
    chart = yaml.safe_load(chart_yaml.read_text())
    chart["name"] = name
    chart["version"] = version
    chart["appVersion"] = app_version
    chart_yaml.write_text(yaml.safe_dump(chart, sort_keys=False))

    values_path = staged / "values.yaml"
    values = yaml.safe_load(values_path.read_text())
    for component, image in CHART_IMAGES.items():
        image_config = values[component]["image"]
        if image_config.get("digest"):
            sys.exit(
                f"ERROR: {component}.image.digest must be cleared for a tagged release"
            )
        image_config["repository"] = f"{image_registry.rstrip('/')}/{image}"
        image_config["tag"] = app_version
    values_path.write_text(yaml.safe_dump(values, sort_keys=False))
    return staged


def _publish(args: argparse.Namespace, tgz: pathlib.Path) -> None:
    # Authentication is performed separately with `helm registry login`.
    subprocess.check_call(["helm", "push", str(tgz), args.chart_repository])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--chart-repository",
        required=True,
        help="OCI repository, e.g. oci://registry.example.com/team/charts",
    )
    parser.add_argument("-v", "--version", required=True, help="Chart version")
    parser.add_argument(
        "-a", "--app-version", required=True, help="Image tag the chart deploys"
    )
    parser.add_argument("-n", "--name", default="semanexus", help="Chart name")
    parser.add_argument("--chart-dir", default=str(REPO_ROOT / "helm" / "semanexus"))
    parser.add_argument(
        "--image-registry",
        required=True,
        help="Where values.yaml must say the images are: their published path",
    )
    parser.add_argument("-r", "--dry-run", action="store_true")
    args = parser.parse_args()

    chart_dir = pathlib.Path(args.chart_dir)
    if not chart_dir.is_dir():
        sys.exit(f"ERROR: chart directory does not exist: {chart_dir}")

    if not re.fullmatch(r"[a-z0-9](?:[-a-z0-9]*[a-z0-9])?", args.name):
        parser.error("chart name must be a lowercase DNS label")
    if not re.fullmatch(
        r"oci://[A-Za-z0-9._:-]+(?:/[A-Za-z0-9._-]+)+", args.chart_repository
    ):
        parser.error("chart repository must be an explicit oci://host/path")
    if not re.fullmatch(
        r"[A-Za-z0-9._:-]+(?:/[A-Za-z0-9._-]+)+", args.image_registry.rstrip("/")
    ):
        parser.error("image registry must be an explicit host/path")
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+(?:[-+][0-9A-Za-z.-]+)?", args.version):
        parser.error("chart version must be SemVer")
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}", args.app_version):
        parser.error("app version must be a valid image tag")
    staged = _stage(
        chart_dir, args.name, args.version, args.app_version, args.image_registry
    )
    values = yaml.safe_load((staged / "values.yaml").read_text())
    errors = _check_images(values, args.image_registry.rstrip("/"), args.app_version)
    if errors:
        print("ERROR: values.yaml does not match this release:", file=sys.stderr)
        for error in errors:
            print(f"  {error}", file=sys.stderr)
        sys.exit(1)

    subprocess.check_call(
        ["helm", "package", str(DIST_DIR / args.name), "--destination", str(DIST_DIR)]
    )
    tgz = DIST_DIR / f"{args.name}-{args.version}.tgz"
    if not tgz.is_file():
        sys.exit(f"ERROR: helm package did not produce {tgz}")

    if args.dry_run:
        print(f"[DRY RUN] Chart packaged: {tgz}")
        print(
            f"[DRY RUN] Skipping OCI push to {args.chart_repository}/{args.name}:{args.version}"
        )
        return
    _publish(args, tgz)


if __name__ == "__main__":
    main()
