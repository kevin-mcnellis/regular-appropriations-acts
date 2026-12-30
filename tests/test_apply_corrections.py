"""Purpose: Verify scripts/apply_corrections.py enforces input integrity,
    exact-once exclusion matching, atomic output swapping, and the approved
    v1.0.0 -> v1.1.1 regular appropriations roster correction.

Inputs:
    - Real v1.0.0 data/regular_appropriations_acts.csv (read-only via git show
      v1.0.0:...) for the end-to-end integration test; synthetic temp CSVs
      created per test for error-handling and boundary checks.

Outputs:
    - Console unittest results only; all generated files live inside
      TemporaryDirectory instances removed after each test.

Key: n/a (test module; asserts output dataset uniqueness on
    (funding_period, citation, division, jurisdiction)).

Run by: python3 -m unittest discover -s tests

Randomness: none
"""
import csv
import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import apply_corrections as ac  # noqa: E402

# Expected values sourced from:
# - v1.0.0 baseline: data/regular_appropriations_acts.csv tagged v1.0.0
#   (2,290 rows, 2,014 laws, SHA-256 a6f415b2592fd7ca57afd132059965d8a601376a7a18e7e3f0e972ee7e5cb60d)
# - Approved exclusion inventory: Kevin's Dec. 29, 2026 handoff Decisions 2A & 4B
#   plus Dec. 30, 2026 CY1795 Ch. 6 <-> Ch. 46 swap (v1.1.1)
#   (31 pre-1843 + 18 modern CR + 2 mid-century = 51 removed rows -> 2,239 rows,
#   1,976 distinct citations, SHA-256 91ada02610fc44f01e0f7bd6575bcfb2e05c25f6ce052ccc9e0a44b0cc4a47c7)
EXPECTED_V100_SHA256 = "a6f415b2592fd7ca57afd132059965d8a601376a7a18e7e3f0e972ee7e5cb60d"
EXPECTED_V111_SHA256 = "91ada02610fc44f01e0f7bd6575bcfb2e05c25f6ce052ccc9e0a44b0cc4a47c7"
EXPECTED_COLUMNS = [
    "funding_period",
    "act_name",
    "statutory_title",
    "citation",
    "division",
    "enacted_date",
    "jurisdiction",
    "govinfo_pdf",
]
EXPECTED_REMOVAL_COLUMNS = EXPECTED_COLUMNS + [
    "removal_category",
    "reason",
    "superseded_by_or_note",
]


def _load_v100_bytes() -> bytes:
    """Read immutable v1.0.0 CSV bytes from the local Git tag."""
    result = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "show", "v1.0.0:data/regular_appropriations_acts.csv"],
        check=True,
        capture_output=True,
    )
    data = result.stdout
    assert hashlib.sha256(data).hexdigest() == EXPECTED_V100_SHA256
    return data


def _write_sentinel_outputs(base: Path) -> tuple[Path, Path, Path, dict[Path, bytes]]:
    """Create pre-existing output files to confirm failed runs never alter them."""
    out_csv = base / "regular_appropriations_acts.csv"
    removals_csv = base / "removals_2026-12-30.csv"
    checksums = base / "CHECKSUMS.sha256"
    sentinels = {
        out_csv: b"SENTINEL_OUTPUT\n",
        removals_csv: b"SENTINEL_REMOVALS\n",
        checksums: b"SENTINEL_CHECKSUMS\n",
    }
    for path, content in sentinels.items():
        path.write_bytes(content)
    return out_csv, removals_csv, checksums, sentinels


def _assert_sentinels_intact(testcase: unittest.TestCase, sentinels: dict[Path, bytes]) -> None:
    """Confirm pre-existing target files match their exact original bytes."""
    for path, expected in sentinels.items():
        testcase.assertTrue(path.exists(), f"Missing sentinel file: {path}")
        testcase.assertEqual(path.read_bytes(), expected, f"Sentinel altered: {path}")


class ApplyCorrectionsTests(unittest.TestCase):
    """Behavior, boundary, and atomic-swap tests for apply_corrections.py."""

    def test_missing_input_fails_without_writing_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            missing = base / "does_not_exist.csv"
            out_csv = base / "out.csv"
            removals_csv = base / "removals.csv"
            checksums = base / "CHECKSUMS.sha256"
            with self.assertRaises((FileNotFoundError, ValueError)):
                ac.apply_corrections(missing, out_csv, removals_csv, checksums)
            self.assertFalse(out_csv.exists())
            self.assertFalse(removals_csv.exists())
            self.assertFalse(checksums.exists())

    def test_symlink_input_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            target = base / "real.csv"
            target.write_bytes(_load_v100_bytes())
            link = base / "link.csv"
            link.symlink_to(target)
            out_csv, removals_csv, checksums, sentinels = _write_sentinel_outputs(base)
            with self.assertRaises(ValueError):
                ac.apply_corrections(link, out_csv, removals_csv, checksums)
            _assert_sentinels_intact(self, sentinels)

    def test_empty_and_header_only_inputs_fail_without_writing_outputs(self) -> None:
        for label, content in [
            ("empty", b""),
            ("header_only", b'"funding_period","act_name","statutory_title","citation","division","enacted_date","jurisdiction","govinfo_pdf"\r\n'),
        ]:
            with self.subTest(label=label), tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp)
                src = base / "input.csv"
                src.write_bytes(content)
                out_csv = base / "out.csv"
                removals_csv = base / "removals.csv"
                checksums = base / "CHECKSUMS.sha256"
                with self.assertRaises(ValueError):
                    ac.apply_corrections(
                        src, out_csv, removals_csv, checksums, skip_input_hash_check=True
                    )
                self.assertFalse(out_csv.exists())
                self.assertFalse(removals_csv.exists())
                self.assertFalse(checksums.exists())

    def test_wrong_header_or_missing_column_fails(self) -> None:
        bad_csv = (
            b'"funding_period","act_name","statutory_title","citation","division","enacted_date","jurisdiction"\r\n'
            b'"CY1789","Test","Test","Ch. 23, 1 Stat. 95","","1789-09-29","Support of Government"\r\n'
        )
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            src = base / "bad_header.csv"
            src.write_bytes(bad_csv)
            out_csv, removals_csv, checksums, sentinels = _write_sentinel_outputs(base)
            with self.assertRaises(ValueError):
                ac.apply_corrections(
                    src, out_csv, removals_csv, checksums, skip_input_hash_check=True
                )
            _assert_sentinels_intact(self, sentinels)

    def test_input_sha256_mismatch_preserves_existing_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            src = base / "tampered.csv"
            # Change one byte so the default v1.0.0 SHA-256 check rejects it.
            src.write_bytes(_load_v100_bytes() + b"\r\n")
            out_csv, removals_csv, checksums, sentinels = _write_sentinel_outputs(base)
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                ac.apply_corrections(src, out_csv, removals_csv, checksums)
            _assert_sentinels_intact(self, sentinels)

    def test_missing_exclusion_target_row_fails_and_names_key(self) -> None:
        v100 = _load_v100_bytes().decode("utf-8").splitlines(keepends=True)
        # Remove the FY1996 P.L. 104-99 Foreign Operations row (one of 51 targets).
        filtered = [line for line in v100 if "P.L. 104-99" not in line]
        self.assertEqual(len(v100) - len(filtered), 1)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            src = base / "missing_target.csv"
            src.write_bytes("".join(filtered).encode("utf-8"))
            out_csv, removals_csv, checksums, sentinels = _write_sentinel_outputs(base)
            with self.assertRaisesRegex(ValueError, "P\\.L\\. 104-99"):
                ac.apply_corrections(
                    src, out_csv, removals_csv, checksums, skip_input_hash_check=True
                )
            _assert_sentinels_intact(self, sentinels)

    def test_duplicate_exclusion_match_fails_without_modifying_outputs(self) -> None:
        v100 = _load_v100_bytes().decode("utf-8").splitlines(keepends=True)
        target_lines = [line for line in v100 if "P.L. 104-99" in line]
        self.assertEqual(len(target_lines), 1)
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            src = base / "dup_target.csv"
            src.write_bytes("".join(v100 + target_lines).encode("utf-8"))
            out_csv, removals_csv, checksums, sentinels = _write_sentinel_outputs(base)
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                ac.apply_corrections(
                    src, out_csv, removals_csv, checksums, skip_input_hash_check=True
                )
            _assert_sentinels_intact(self, sentinels)

    def test_bom_and_malformed_row_inputs_fail_without_modifying_outputs(self) -> None:
        bom_csv = b"\xef\xbb\xbf" + (
            b'"funding_period","act_name","statutory_title","citation","division","enacted_date","jurisdiction","govinfo_pdf"\r\n'
            b'"CY1789","Test","Test","Ch. 23, 1 Stat. 95","","1789-09-29","Support of Government","https://example.org"\r\n'
        )
        malformed_csv = (
            b'"funding_period","act_name","statutory_title","citation","division","enacted_date","jurisdiction","govinfo_pdf"\r\n'
            b'"CY1789","Test","Test","Ch. 23, 1 Stat. 95","","1789-09-29","Support of Government"\r\n'
        )
        for label, payload, pattern in [
            ("utf8_bom", bom_csv, "BOM"),
            ("malformed_row", malformed_csv, "Malformed"),
        ]:
            with self.subTest(label=label), tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp)
                src = base / "bad.csv"
                src.write_bytes(payload)
                out_csv, removals_csv, checksums, sentinels = _write_sentinel_outputs(base)
                with self.assertRaisesRegex(ValueError, pattern):
                    ac.apply_corrections(
                        src, out_csv, removals_csv, checksums, skip_input_hash_check=True
                    )
                _assert_sentinels_intact(self, sentinels)

    def test_colliding_and_symlink_destinations_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            src = base / "v100.csv"
            src.write_bytes(_load_v100_bytes())
            out_csv, removals_csv, checksums, sentinels = _write_sentinel_outputs(base)

            with self.assertRaisesRegex(ValueError, "distinct"):
                ac.apply_corrections(src, out_csv, removals_csv, out_csv)
            _assert_sentinels_intact(self, sentinels)

            sym_target = base / "real_target.csv"
            sym_target.write_bytes(b"KEEP_ME\n")
            sym_out = base / "sym_out.csv"
            sym_out.symlink_to(sym_target)
            with self.assertRaisesRegex(ValueError, "symlink"):
                ac.apply_corrections(src, sym_out, removals_csv, checksums)
            self.assertEqual(sym_target.read_bytes(), b"KEEP_ME\n")
            _assert_sentinels_intact(self, sentinels)

    def test_failure_after_staging_before_swap_preserves_outputs_and_cleans_temps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            src = base / "v100.csv"
            src.write_bytes(_load_v100_bytes())
            out_csv, removals_csv, checksums, sentinels = _write_sentinel_outputs(base)

            with mock.patch(
                "apply_corrections._verify_staged_outputs",
                side_effect=ValueError("simulated post-build verification failure"),
            ):
                with self.assertRaisesRegex(ValueError, "post-build"):
                    ac.apply_corrections(src, out_csv, removals_csv, checksums)

            _assert_sentinels_intact(self, sentinels)
            leftovers = sorted(p.name for p in base.iterdir() if ".tmp" in p.name or ".bak" in p.name)
            self.assertEqual(leftovers, [], f"Temp files left behind: {leftovers}")

    def test_cli_entrypoint_reproduces_outputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            src = base / "v100.csv"
            src.write_bytes(_load_v100_bytes())
            out_csv = base / "out.csv"
            removals_csv = base / "removals.csv"
            checksums = base / "CHECKSUMS.sha256"

            result = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS_DIR / "apply_corrections.py"),
                    "--input",
                    str(src),
                    "--output",
                    str(out_csv),
                    "--removals",
                    str(removals_csv),
                    "--checksums",
                    str(checksums),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            self.assertIn("kept 2239 rows across 1976 unique citations (removed 51)", result.stdout)
            # source: approved v1.1.1 output SHA-256 (Dec. 30, 2026 CY1795 Ch. 6 <-> Ch. 46 swap)
            self.assertEqual(hashlib.sha256(out_csv.read_bytes()).hexdigest(), EXPECTED_V111_SHA256)
            # source: POSIX readable permissions expected for repository data files
            self.assertEqual(os.stat(out_csv).st_mode & 0o777, 0o644)

    def test_failure_during_atomic_swap_preserves_existing_outputs_and_cleans_temps(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            src = base / "v100.csv"
            src.write_bytes(_load_v100_bytes())
            out_csv, removals_csv, checksums, sentinels = _write_sentinel_outputs(base)
            real_replace = os.replace
            calls = {"n": 0}

            def fail_on_second_replace(src_path: str | os.PathLike[str], dst_path: str | os.PathLike[str]) -> None:
                calls["n"] += 1
                if calls["n"] == 2:
                    raise OSError("simulated swap failure")
                real_replace(src_path, dst_path)

            with mock.patch("apply_corrections.os.replace", side_effect=fail_on_second_replace):
                with self.assertRaises(OSError):
                    ac.apply_corrections(src, out_csv, removals_csv, checksums)

            # Even though replace #1 ran before #2 failed, rollback must restore all originals.
            _assert_sentinels_intact(self, sentinels)
            leftovers = sorted(p.name for p in base.iterdir() if ".tmp" in p.name or ".bak" in p.name)
            self.assertEqual(leftovers, [], f"Temp/backup files left behind: {leftovers}")

    def test_full_v100_to_v111_correction_matches_approved_spec(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            src = base / "regular_appropriations_acts.csv"
            src.write_bytes(_load_v100_bytes())
            removals_csv = base / "corrections" / "removals_2026-12-30.csv"
            checksums = base / "CHECKSUMS.sha256"

            # Run in-place on the temp copy, matching the real release command.
            summary = ac.apply_corrections(src, src, removals_csv, checksums)

            out_bytes = src.read_bytes()
            self.assertFalse(out_bytes.startswith(b"\xef\xbb\xbf"))
            # source: approved v1.1.1 output SHA-256 (Dec. 30, 2026 CY1795 Ch. 6 <-> Ch. 46 swap)
            self.assertEqual(hashlib.sha256(out_bytes).hexdigest(), EXPECTED_V111_SHA256)
            # source: v1.0.0 2,291 CRLF lines minus 51 approved removals = 2,240 CRLF lines, 0 bare LF
            self.assertEqual(out_bytes.count(b"\r\n"), 2240)
            self.assertEqual(out_bytes.count(b"\n") - out_bytes.count(b"\r\n"), 0)

            raw_lines = out_bytes.decode("utf-8").splitlines()
            # source: v1.0.0 2,291 lines minus 51 approved removals (handoff Decisions 2A & 4B)
            self.assertEqual(len(raw_lines), 2240)
            self.assertTrue(all(line.startswith('"') and line.endswith('"') for line in raw_lines))

            with src.open("r", encoding="utf-8", newline="") as f:
                reader = csv.DictReader(f)
                # source: v1.0.0 header schema (DATA_DICTIONARY.md)
                self.assertEqual(reader.fieldnames, EXPECTED_COLUMNS)
                kept = list(reader)

            # source: 2,290 v1.0.0 rows minus 51 approved removals = 2,239 rows, 1,976 citations
            self.assertEqual(len(kept), 2239)
            self.assertEqual(summary["kept_rows"], 2239)
            # source: v1.0.0 2,014 citations minus 38 fully removed citations = 1,976 unique citations
            self.assertEqual(summary["unique_citations"], 1976)
            # source: handoff Decision 2A (31 pre-1843 + 18 modern CR + 2 mid-century = 51 removed rows)
            self.assertEqual(summary["removed_rows"], 51)
            # source: v1.0.0 2,014 citations minus 38 fully removed citations = 1,976 unique citations
            self.assertEqual(len({r["citation"] for r in kept}), 1976)
            keys = [(r["funding_period"], r["citation"], r["division"], r["jurisdiction"]) for r in kept]
            # source: all 2,239 kept rows must have unique 4-tuple keys
            self.assertEqual(len(set(keys)), 2239)

            # Confirm all MUST-STAY edge cases remain in the corrected roster (handoff Section 2 + v1.1.1 CY1795 swap).
            # source: handoff Section 2 (CY1789 Ch. 23, 1 Stat. 95 retained)
            self.assertTrue(any(r["funding_period"] == "CY1789" and r["citation"] == "Ch. 23, 1 Stat. 95" for r in kept))
            # source: v1.1.1 CY1795 statutory text review (Ch. 46 full-year act retained; Ch. 6 interim advance removed)
            self.assertTrue(any((r["funding_period"], r["citation"], r["division"]) == ("CY1795", "Ch. 46, 1 Stat. 438", "") for r in kept))
            self.assertFalse(any((r["funding_period"], r["citation"], r["division"]) == ("CY1795", "Ch. 6, 1 Stat. 404", "") for r in kept))
            # source: v1.0.0 DATA_DICTIONARY.md (H1843 has 6 transition rows; all retained)
            self.assertEqual(sum(1 for r in kept if r["funding_period"] == "H1843"), 6)
            # source: handoff Section 2 (FY1983 P.L. 97-377 CJS 96 Stat. 1866 retained)
            self.assertTrue(any(r["funding_period"] == "FY1983" and r["citation"] == "P.L. 97-377" and r["division"] == "96 Stat. 1866" for r in kept))
            # source: handoff Section 2 (FY1982 P.L. 97-51 Leg. Branch 95 Stat. 959 retained)
            self.assertTrue(any(r["funding_period"] == "FY1982" and r["citation"] == "P.L. 97-51" and r["division"] == "95 Stat. 959" and r["jurisdiction"] == "Legislative Branch" for r in kept))

            # Confirm removals audit table structure and category counts.
            with removals_csv.open("r", encoding="utf-8", newline="") as f:
                rem_reader = csv.DictReader(f)
                # source: handoff Section 1 (8 original columns + 3 audit columns)
                self.assertEqual(rem_reader.fieldnames, EXPECTED_REMOVAL_COLUMNS)
                rem_rows = list(rem_reader)

            # source: handoff Decisions 2A (31 pre-1843 + 18 modern CR + 2 mid-century = 51)
            self.assertEqual(len(rem_rows), 51)
            cat_counts = {}
            for r in rem_rows:
                cat = r["removal_category"]
                cat_counts[cat] = cat_counts.get(cat, 0) + 1
                self.assertTrue(r["reason"].strip(), f"Blank reason for {r}")
                self.assertTrue(r["superseded_by_or_note"].strip(), f"Blank note for {r}")
            self.assertEqual(
                cat_counts,
                {
                    "pre_1843_partial_interim_or_addon": 31,
                    "modern_temporary_or_superseded_cr": 18,
                    "mid_century_duplicate_or_onetime": 2,
                },
            )

            # source: v1.1.1 CY1795 statutory text review (Ch. 6 interim advance moved into removals)
            self.assertTrue(any((r["funding_period"], r["citation"], r["division"]) == ("CY1795", "Ch. 6, 1 Stat. 404", "") for r in rem_rows))
            # Confirm CHECKSUMS.sha256 matches the written output file.
            self.assertEqual(
                checksums.read_text(encoding="utf-8"),
                f"{EXPECTED_V111_SHA256}  {src.name}\n",
            )


if __name__ == "__main__":
    unittest.main()
