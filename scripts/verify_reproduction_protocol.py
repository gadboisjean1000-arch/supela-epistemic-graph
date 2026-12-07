"""Protocole automatisé et non destructif de vérification CR-01 à CR-05.

Implémente de façon fail-closed la règle de passage vers `PASS_CODE_REPRODUIT` :
    PASS_CODE_REPRODUIT <=> CR-01 ∧ CR-02 ∧ CR-03 ∧ CR-04 ∧ CR-05

Toutes les mutations (MUT-CE001, MUT-CE002) sont exécutées exclusivement dans un
répertoire temporaire isolé afin de ne jamais altérer les sources de référence.
"""

from __future__ import annotations

import argparse
import hashlib
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

REFERENCE_PYTHON_VERSION = "3.12.16"
EXPECTED_TEST_COUNT = 18
EXPECTED_ANCHORED_FILES = (
    "engine/__init__.py",
    "engine/epistemic_graph.py",
    "engine/crosswalk_adapter.py",
    "tests/__init__.py",
    "tests/test_epistemic_graph.py",
    "tests/test_crosswalk_ce002.py",
)

MUT_CE001_TARGET = (
    "        elif sat_sup:\n"
    "            status = Status.ESTABLISHED"
)
MUT_CE001_REPLACEMENT = (
    "        elif sat_sup:\n"
    "            status = Status.UNKNOWN if con_sup else Status.ESTABLISHED"
)

MUT_CE002_TARGET = '            "epistemic_status": sys_snap.status.value,'
MUT_CE002_REPLACEMENT = (
    '            "epistemic_status": Status.ESTABLISHED.value if opa_passed else sys_snap.status.value,'
)


@dataclass(frozen=True)
class SuiteRunResult:
    returncode: int
    ran_count: int
    clean_ok: bool
    failing_tests: tuple[str, ...]
    raw_output: str


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_anchors_from_registry(registry_path: Path) -> dict[str, str]:
    """Extrait les 6 ancres SHA-256 consignées dans docs/REGISTRE_CE.md."""
    text = registry_path.read_text(encoding="utf-8")
    pattern = re.compile(r"(?m)^([0-9a-f]{64})  ([^\s]+)$")
    anchors: dict[str, str] = {}
    for digest, rel_path in pattern.findall(text):
        if rel_path in anchors:
            raise ValueError(f"Ancre dupliquée dans le registre pour '{rel_path}'.")
        anchors[rel_path] = digest
    return anchors


def verify_sha256_anchors(
    root: Path,
    anchors: dict[str, str],
) -> tuple[bool, list[str]]:
    """Vérifie CR-01 (6/6 ancres SHA-256) sur le répertoire `root`."""
    details: list[str] = []
    if tuple(anchors.keys()) != EXPECTED_ANCHORED_FILES and set(anchors.keys()) != set(
        EXPECTED_ANCHORED_FILES
    ):
        details.append(
            f"Jeu d'ancres inattendu : {sorted(anchors.keys())} != {sorted(EXPECTED_ANCHORED_FILES)}"
        )
        return False, details

    all_ok = True
    for rel_path in EXPECTED_ANCHORED_FILES:
        file_path = root / rel_path
        if not file_path.is_file():
            details.append(f"MANQUANT : {rel_path}")
            all_ok = False
            continue
        actual = _sha256_file(file_path)
        expected = anchors[rel_path]
        if actual != expected:
            details.append(f"DIVERGENCE : {rel_path} ({actual} != {expected})")
            all_ok = False
        else:
            details.append(f"OK : {rel_path} ({actual})")
    return all_ok, details


def verify_python_version(allow_matrix: list[str] | None) -> tuple[bool, str, str]:
    """Vérifie CR-02 contre la version de référence ou une matrice explicite."""
    current = platform.python_version()
    sys_name = platform.system()
    machine = platform.machine().lower()
    accepted = allow_matrix if allow_matrix else [REFERENCE_PYTHON_VERSION]
    is_ref = (
        current == REFERENCE_PYTHON_VERSION
        and sys_name == "Linux"
        and machine in ("x86_64", "amd64")
    )

    if current not in accepted:
        return (
            False,
            "NON QUALIFIÉ",
            f"current={current} ({sys_name} {machine}), accepted={accepted}",
        )

    tier = "RÉFÉRENCE" if is_ref else "CANDIDAT"
    return True, tier, f"current={current} ({sys_name} {machine}), accepted={accepted}"


def run_unittest_suite(cwd: Path) -> SuiteRunResult:
    """Exécute la commande canonique `unittest` et analyse la sortie complète."""
    env = dict(os.environ)
    env["PYTHONPATH"] = str(cwd)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "unittest",
            "discover",
            "-s",
            "tests",
            "-p",
            "test_*.py",
            "-v",
        ],
        cwd=cwd,
        env=env,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
        check=False,
    )
    combined = (proc.stdout + "\n" + proc.stderr).strip()
    ran_match = re.search(r"Ran (\d+) tests? in", combined)
    ran_count = int(ran_match.group(1)) if ran_match else 0
    clean_ok = proc.returncode == 0 and bool(re.search(r"(?m)^OK$", combined))
    failing = tuple(
        re.findall(r"(?m)^(?:FAIL|ERROR): ([^\s]+)", combined)
    )
    return SuiteRunResult(
        returncode=proc.returncode,
        ran_count=ran_count,
        clean_ok=clean_ok,
        failing_tests=failing,
        raw_output=combined,
    )


def _apply_unique_mutation(file_path: Path, target: str, replacement: str) -> bytes:
    """Remplace une unique occurrence exacte et retourne le contenu d'origine."""
    original_bytes = file_path.read_bytes()
    content = original_bytes.decode("utf-8")
    count = content.count(target)
    if count != 1:
        raise RuntimeError(
            f"Cible de mutation introuvable ou ambiguë dans {file_path} (occurrences={count})."
        )
    mutated = content.replace(target, replacement, 1)
    with file_path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(mutated)
    return original_bytes


def run_mutation_protocol(
    workspace_root: Path,
    anchors: dict[str, str],
) -> tuple[bool, dict[str, object]]:
    """Exécute CR-04 (MUT-CE001 + MUT-CE002 + restauration + revérification)."""
    report: dict[str, object] = {}

    with tempfile.TemporaryDirectory(prefix="supela_cr04_") as tmp:
        tmp_root = Path(tmp)
        shutil.copytree(workspace_root / "engine", tmp_root / "engine")
        shutil.copytree(workspace_root / "tests", tmp_root / "tests")

        pre_ok, pre_details = verify_sha256_anchors(tmp_root, anchors)
        if not pre_ok:
            report["error"] = f"Copie temporaire invalide : {pre_details}"
            return False, report

        # --- MUT-CE001 ---
        epistemic_file = tmp_root / "engine" / "epistemic_graph.py"
        orig_epistemic = _apply_unique_mutation(
            epistemic_file, MUT_CE001_TARGET, MUT_CE001_REPLACEMENT
        )
        mut1_res = run_unittest_suite(tmp_root)
        epistemic_file.write_bytes(orig_epistemic)
        restored_1_ok = _sha256_file(epistemic_file) == anchors["engine/epistemic_graph.py"]
        mut1_killed = (
            mut1_res.returncode != 0
            and "test_ce001_ca01_ca03_disjunctive_alternative_preserves_established"
            in mut1_res.failing_tests
        )
        report["MUT-CE001"] = {
            "killed": mut1_killed,
            "failing_tests": mut1_res.failing_tests,
            "restored_sha256_ok": restored_1_ok,
        }

        # --- MUT-CE002 ---
        adapter_file = tmp_root / "engine" / "crosswalk_adapter.py"
        orig_adapter = _apply_unique_mutation(
            adapter_file, MUT_CE002_TARGET, MUT_CE002_REPLACEMENT
        )
        mut2_res = run_unittest_suite(tmp_root)
        adapter_file.write_bytes(orig_adapter)
        restored_2_ok = _sha256_file(adapter_file) == anchors["engine/crosswalk_adapter.py"]
        mut2_killed = (
            mut2_res.returncode != 0
            and "test_ce002_opa_pass_without_evidence_remains_unknown"
            in mut2_res.failing_tests
        )
        report["MUT-CE002"] = {
            "killed": mut2_killed,
            "failing_tests": mut2_res.failing_tests,
            "restored_sha256_ok": restored_2_ok,
        }

        tmp_post_ok, _ = verify_sha256_anchors(tmp_root, anchors)
        tmp_suite_post = run_unittest_suite(tmp_root)
        report["tmp_restored_ok"] = (
            tmp_post_ok
            and tmp_suite_post.clean_ok
            and tmp_suite_post.ran_count == EXPECTED_TEST_COUNT
        )

    # Revérification obligatoire sur le dépôt de travail réel
    ws_post_ok, ws_post_details = verify_sha256_anchors(workspace_root, anchors)
    ws_suite_post = run_unittest_suite(workspace_root)
    report["workspace_sha256_ok"] = ws_post_ok
    report["workspace_sha256_details"] = ws_post_details
    report["workspace_post_suite"] = ws_suite_post

    all_ok = (
        mut1_killed
        and restored_1_ok
        and mut2_killed
        and restored_2_ok
        and bool(report["tmp_restored_ok"])
        and ws_post_ok
        and ws_suite_post.clean_ok
        and ws_suite_post.ran_count == EXPECTED_TEST_COUNT
    )
    return all_ok, report


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="Vérification fail-closed CR-01 à CR-05 (avec mutations MUT-CE001/MUT-CE002)."
    )
    parser.add_argument(
        "--operator",
        default="local_operator",
        help="Identifiant de l'opérateur exécutant le témoin CR-05.",
    )
    parser.add_argument(
        "--allow-python-versions",
        default="",
        help=(
            "Matrice explicite de versions Python acceptées séparées par des virgules "
            f"(par défaut : exactement {REFERENCE_PYTHON_VERSION})."
        ),
    )
    args = parser.parse_args(argv)

    workspace_root = Path(__file__).resolve().parent.parent
    registry_path = workspace_root / "docs" / "REGISTRE_CE.md"
    timestamp_utc = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    anchors = parse_anchors_from_registry(registry_path)

    # CR-01 : intégrité SHA-256
    cr01_ok, cr01_details = verify_sha256_anchors(workspace_root, anchors)

    # CR-02 : version Python exacte ou matrice explicite
    matrix = [
        item.strip()
        for item in args.allow_python_versions.split(",")
        if item.strip()
    ] or None
    cr02_ok, cr02_tier, cr02_detail = verify_python_version(matrix)

    # CR-03 : exécution canonique 18/18 sans test ignoré
    suite_res = run_unittest_suite(workspace_root)
    cr03_ok = suite_res.clean_ok and suite_res.ran_count == EXPECTED_TEST_COUNT

    # CR-04 : protocole de test par mutation obligatoire
    cr04_ok, cr04_report = run_mutation_protocol(workspace_root, anchors)

    # CR-05 : témoin d'exécution horodaté complet
    cr05_ok = bool(args.operator.strip()) and bool(suite_res.raw_output)

    overall_ok = cr01_ok and cr02_ok and cr03_ok and cr04_ok and cr05_ok

    print("=== TÉMOIN D'EXÉCUTION CR-01 À CR-05 ===")
    print(f"Horodatage UTC : {timestamp_utc}")
    print(f"Opérateur      : {args.operator}")
    print(f"OS             : {platform.platform()}")
    print(f"Python         : {platform.python_version()}")
    print()
    print(f"CR-01 (SHA-256 6/6)           : {'PASS' if cr01_ok else 'FAIL'}")
    for line in cr01_details:
        print(f"  - {line}")
    print(
        f"CR-02 (Environnement Python)  : {'PASS' if cr02_ok else 'FAIL'} "
        f"[{cr02_tier}] ({cr02_detail})"
    )
    print(
        f"CR-03 (Suite {EXPECTED_TEST_COUNT}/{EXPECTED_TEST_COUNT}, 0 skip)   : "
        f"{'PASS' if cr03_ok else 'FAIL'} (ran={suite_res.ran_count}, clean_ok={suite_res.clean_ok})"
    )
    print(f"CR-04 (Protocole mutations)   : {'PASS' if cr04_ok else 'FAIL'}")
    for mut_id in ("MUT-CE001", "MUT-CE002"):
        mut_info = cr04_report.get(mut_id, {})
        print(f"  - {mut_id} : {mut_info}")
    print(
        f"  - Restauration temporaire OK : {cr04_report.get('tmp_restored_ok')}, "
        f"Dépôt SHA-256 OK : {cr04_report.get('workspace_sha256_ok')}"
    )
    post_suite = cr04_report.get("workspace_post_suite")
    if isinstance(post_suite, SuiteRunResult):
        print(
            f"  - Revérification finale      : ran={post_suite.ran_count}, clean_ok={post_suite.clean_ok}"
        )
    print(f"CR-05 (Témoin horodaté)       : {'PASS' if cr05_ok else 'FAIL'}")
    print()
    if overall_ok:
        verdict = (
            f"CR-01..CR-05 SATISFAITS [{cr02_tier}] "
            "(statut reste PASS_CODE_LOCAL_RAPPORTÉ tant que non consigné par opérateur indépendant ; "
            "CANDIDAT n'emporte pas promotion automatique)"
        )
    else:
        verdict = "ÉCHEC — PROMOTION INTERDITE (fail-closed)"
    print(f"VERDICT PROTOCOLAIRE : {verdict}")
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
