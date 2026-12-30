"""Purpose: Produce the v1.1.1 (2026-12-30) corrected regular appropriations
    acts roster and its removals audit table deterministically from the archived
    v1.0.0 (2026-12-17) CSV.

Inputs:
    - data/regular_appropriations_acts.csv at tag v1.0.0 (2026-12-17):
      2,290 rows, 2,014 distinct citations, UTF-8 (no BOM), QUOTE_ALL, CRLF,
      SHA-256 a6f415b2592fd7ca57afd132059965d8a601376a7a18e7e3f0e972ee7e5cb60d.

Outputs:
    - data/regular_appropriations_acts.csv (v1.1.1): 2,239 rows, 1,976 distinct
      citations, UTF-8 (no BOM), QUOTE_ALL, CRLF.
    - corrections/removals_2026-12-30.csv: all 51 removed rows with their
      original 8 columns plus removal_category, reason, and
      superseded_by_or_note.
    - data/CHECKSUMS.sha256: SHA-256 checksum line for the corrected CSV.

Key: (funding_period, citation, division, jurisdiction) — asserted unique
    across all 2,239 kept rows before any output file is replaced.

Run by:
    git show v1.0.0:data/regular_appropriations_acts.csv > /tmp/regular_appropriations_acts_v1.0.0.csv
    python3 scripts/apply_corrections.py \
        --input /tmp/regular_appropriations_acts_v1.0.0.csv \
        --output data/regular_appropriations_acts.csv \
        --removals corrections/removals_2026-12-30.csv \
        --checksums data/CHECKSUMS.sha256

Randomness: none
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import os
import stat
import sys
import tempfile
from pathlib import Path

EXPECTED_V100_SHA256 = "a6f415b2592fd7ca57afd132059965d8a601376a7a18e7e3f0e972ee7e5cb60d"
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
REMOVAL_AUDIT_COLUMNS = [
    "removal_category",
    "reason",
    "superseded_by_or_note",
]
REMOVAL_COLUMNS = EXPECTED_COLUMNS + REMOVAL_AUDIT_COLUMNS

# Category A: 31 pre-1843 partial, interim, and first-quarter acts.
# Matched by 3-tuple (funding_period, citation, division) with division == "".
PRE_1843_REMOVALS: dict[tuple[str, str, str], tuple[str, str]] = {
    ("CY1795", "Ch. 6, 1 Stat. 404", ""): (
        "Pre-1843 interim lump-sum military advance (§ 2, $500,000) paired with 1794 militia expedition reimbursement (§ 1).",
        "Superseded and folded into full-year CY1795 Military and Naval Establishments act (Ch. 46, 1 Stat. 438, Mar. 3, 1795).",
    ),
    ("CY1796", "Ch. 7, 1 Stat. 450", ""): (
        "Pre-1843 partial appropriation for the military establishment.",
        "Partial interim act prior to full-year CY1796 Army funding.",
    ),
    ("CY1798", "Ch. 2, 1 Stat. 536", ""): (
        "Pre-1843 partial appropriations act.",
        "Partial interim act prior to full-year CY1798 appropriations.",
    ),
    ("CY1802", "Ch. 6, 2 Stat. 131", ""): (
        "Pre-1843 partial appropriations act for Army and civil interim expenses.",
        "Partial interim act prior to full-year CY1802 appropriations.",
    ),
    ("CY1802", "Ch. 15, 2 Stat. 147", ""): (
        "Pre-1843 partial appropriation for the support of government.",
        "Partial interim act prior to full-year CY1802 Support of Government act.",
    ),
    ("CY1803", "Ch. 1, 2 Stat. 199", ""): (
        "Pre-1843 partial appropriation for the naval service.",
        "Partial interim act prior to full-year CY1803 Navy act.",
    ),
    ("CY1805", "Ch. 2, 2 Stat. 307", ""): (
        "Pre-1843 deficiency and partial appropriation for the support of government.",
        "Partial interim act (with CY1804 deficiency) prior to full-year CY1805 act.",
    ),
    ("CY1813", "Ch. 11, 2 Stat. 791", ""): (
        "Pre-1843 partial appropriations act for Army, Navy, and congressional interim expenses.",
        "Partial interim act prior to full-year CY1813 appropriations.",
    ),
    ("CY1814", "Ch. 2, 3 Stat. 93", ""): (
        "Pre-1843 partial appropriations act for Army, Navy, and congressional interim expenses.",
        "Partial interim act prior to full-year CY1814 appropriations.",
    ),
    ("CY1817", "Ch. 7, 3 Stat. 345", ""): (
        "Pre-1843 partial appropriation for subsistence of the army.",
        "Partial interim act prior to full-year CY1817 Army act.",
    ),
    ("CY1819", "Ch. 3, 3 Stat. 478", ""): (
        "Pre-1843 partial appropriation for the military service (with treaty deficit).",
        "Partial interim act prior to full-year CY1819 Army act.",
    ),
    ("CY1820", "Ch. 2, 3 Stat. 539", ""): (
        "Pre-1843 partial appropriation for the military service.",
        "Partial interim act prior to full-year CY1820 Army act.",
    ),
    ("CY1821", "Ch. 8, 3 Stat. 612", ""): (
        "Pre-1843 partial appropriation for the military service.",
        "Partial interim act prior to full-year CY1821 Army act.",
    ),
    ("CY1822", "Ch. 7, 3 Stat. 650", ""): (
        "Pre-1843 partial appropriations for the support of the navy.",
        "Partial interim act prior to full-year CY1822 Navy act.",
    ),
    ("CY1823", "Ch. 3, 3 Stat. 721", ""): (
        "Pre-1843 partial appropriation for the support of government.",
        "Partial interim act prior to full-year CY1823 Support of Government act.",
    ),
    ("CY1824", "Ch. 9, 4 Stat. 3", ""): (
        "Pre-1843 partial appropriation for the support of government.",
        "Partial interim act prior to full-year CY1824 Support of Government act.",
    ),
    ("CY1825", "Ch. 1, 4 Stat. 79", ""): (
        "Pre-1843 partial appropriation for the support of government.",
        "Partial interim act prior to full-year CY1825 Support of Government act.",
    ),
    ("CY1826", "Ch. 1, 4 Stat. 137", ""): (
        "Pre-1843 congressional interim appropriation for member compensation and contingent expenses.",
        "Interim funding act prior to full-year CY1826 Support of Government act.",
    ),
    ("CY1828", "Ch. 1, 4 Stat. 246", ""): (
        "Pre-1843 partial appropriations for the support of government.",
        "Partial interim act prior to full-year CY1828 Support of Government act.",
    ),
    ("CY1829", "Ch. 114, 4 Stat. 310", ""): (
        "Pre-1843 first-quarter appropriation for fortifications.",
        "First-quarter CY1829 bridge act prior to full-year CY1829 Fortifications act.",
    ),
    ("CY1829", "Ch. 117, 4 Stat. 311", ""): (
        "Pre-1843 first-quarter appropriation for the navy.",
        "First-quarter CY1829 bridge act prior to full-year CY1829 Navy act.",
    ),
    ("CY1829", "Ch. 118, 4 Stat. 312", ""): (
        "Pre-1843 first-quarter appropriation for pensions.",
        "First-quarter CY1829 bridge act prior to full-year CY1829 Pensions act.",
    ),
    ("CY1829", "Ch. 123, 4 Stat. 314", ""): (
        "Pre-1843 first-quarter appropriation for the military service.",
        "First-quarter CY1829 bridge act prior to full-year CY1829 Army act.",
    ),
    ("CY1829", "Ch. 1, 4 Stat. 323", ""): (
        "Pre-1843 first-quarter appropriation for the support of government.",
        "First-quarter CY1829 bridge act prior to full-year CY1829 Support of Government act.",
    ),
    ("CY1833", "Ch. 1, 4 Stat. 609", ""): (
        "Pre-1843 'in part' appropriation for the support of government (with CY1832 items).",
        "Partial interim act prior to full-year CY1833 Civil and Diplomatic Expenses act.",
    ),
    ("CY1834", "Ch. 10, 4 Stat. 672", ""): (
        "Pre-1843 'in part' appropriation for the support of government.",
        "Partial interim act prior to full-year CY1834 Civil and Diplomatic Expenses act.",
    ),
    ("CY1836", "Ch. 7, 5 Stat. 2", ""): (
        "Pre-1843 'in part' appropriation for the support of government.",
        "Partial interim act prior to full-year CY1836 Support of Government act.",
    ),
    ("CY1839", "Ch. 1, 5 Stat. 312", ""): (
        "Pre-1843 'in part' appropriation for the support of government (1838 and 1839).",
        "Partial interim act prior to full-year CY1839 Civil and Diplomatic Expenses act.",
    ),
    ("CY1840", "Ch. 1, 5 Stat. 367", ""): (
        "Pre-1843 'in part' appropriation for the support of government.",
        "Partial interim act prior to full-year CY1840 Civil and Diplomatic Expenses act.",
    ),
    ("CY1841", "Ch. 1, 5 Stat. 410", ""): (
        "Pre-1843 'in part' appropriation for the support of government.",
        "Partial interim act prior to full-year CY1841 Civil and Diplomatic Expenses act.",
    ),
    ("CY1842", "Ch. 1, 5 Stat. 469", ""): (
        "Pre-1843 'in part' appropriation for the civil department.",
        "Partial interim act prior to full-year CY1842 Civil and Diplomatic Expenses act.",
    ),
}

# Category B: 18 modern temporary or superseded interim continuing-resolution rows.
# Matched strictly by 4-tuple (funding_period, citation, division, jurisdiction)
# because FY1983, FY1984, and FY1987 share (funding_period, citation, division).
MODERN_CR_REMOVALS: dict[tuple[str, str, str, str], tuple[str, str]] = {
    ("FY1981", "P.L. 96-536", "94 Stat. 3167", "Legislative Branch"): (
        "Temporary continuing-resolution provision that expired June 5, 1981 under § 102(c); not a full-year regular act.",
        "Extended through Sept. 30, 1981 by P.L. 97-12 § 401; Senate funded at FY1980 CR rates.",
    ),
    ("FY1982", "P.L. 97-51", "95 Stat. 961", "Housing and Urban Development and Independent Agencies"): (
        "Superseded interim continuing-resolution entry.",
        "Superseded by P.L. 97-101 (Dec. 23, 1981). P.L. 97-51 Legislative Branch (95 Stat. 959) retained.",
    ),
    ("FY1982", "P.L. 97-92", "95 Stat. 1185", "Transportation"): (
        "Superseded interim continuing-resolution entry.",
        "Superseded by P.L. 97-102 (Dec. 23, 1981).",
    ),
    ("FY1982", "P.L. 97-92", "95 Stat. 1186", "Housing and Urban Development and Independent Agencies"): (
        "Superseded interim continuing-resolution entry.",
        "Superseded by P.L. 97-101 (Dec. 23, 1981).",
    ),
    ("FY1982", "P.L. 97-92", "95 Stat. 1189", "Interior"): (
        "Superseded interim continuing-resolution entry.",
        "Superseded by P.L. 97-100 (Dec. 23, 1981).",
    ),
    ("FY1982", "P.L. 97-92", "95 Stat. 1190", "Agriculture"): (
        "Superseded interim continuing-resolution entry.",
        "Superseded by P.L. 97-103 (Dec. 23, 1981).",
    ),
    ("FY1983", "P.L. 97-377", "96 Stat. 1909", "Interior"): (
        "Superseded interim continuing-resolution entry.",
        "Superseded by P.L. 97-394 (Dec. 30, 1982).",
    ),
    ("FY1983", "P.L. 97-377", "96 Stat. 1909", "Agriculture"): (
        "Duplicate continuing-resolution entry alongside enacted standalone act.",
        "Duplicate of standalone P.L. 97-370 (Dec. 18, 1982).",
    ),
    ("FY1984", "P.L. 98-107", "97 Stat. 740", "District of Columbia"): (
        "Superseded interim continuing-resolution entry.",
        "Superseded by P.L. 98-125 (Oct. 13, 1983).",
    ),
    ("FY1984", "P.L. 98-107", "97 Stat. 740", "Military Construction"): (
        "Superseded interim continuing-resolution entry.",
        "Superseded by P.L. 98-116 (Oct. 11, 1983).",
    ),
    ("FY1985", "P.L. 98-473", "98 Stat. 1876", "Labor, Health and Human Services, and Education"): (
        "Superseded interim continuing-resolution entry.",
        "Superseded by P.L. 98-619 (Nov. 8, 1984).",
    ),
    ("FY1986", "P.L. 99-190", "99 Stat. 1290", "Labor, Health and Human Services, and Education"): (
        "Duplicate continuing-resolution entry alongside enacted standalone act.",
        "Duplicate of standalone P.L. 99-178 (Dec. 12, 1985).",
    ),
    ("FY1987", "P.L. 99-434", "100 Stat. 1078", "Legislative Branch"): (
        "Superseded interim continuing-resolution entry.",
        "Superseded by P.L. 99-591 (Oct. 30, 1986).",
    ),
    ("FY1987", "P.L. 99-464", "100 Stat. 1186", "Legislative Branch"): (
        "Superseded interim continuing-resolution entry.",
        "Superseded by P.L. 99-591 (Oct. 30, 1986).",
    ),
    ("FY1987", "P.L. 99-464", "100 Stat. 1186", "Housing and Urban Development and Independent Agencies"): (
        "Superseded interim continuing-resolution entry.",
        "Superseded by P.L. 99-591 (Oct. 30, 1986).",
    ),
    ("FY1987", "P.L. 99-464", "100 Stat. 1187", "Labor, Health and Human Services, and Education"): (
        "Superseded interim continuing-resolution entry.",
        "Superseded by P.L. 99-591 (Oct. 30, 1986).",
    ),
    ("FY1987", "P.L. 99-464", "100 Stat. 1187", "Transportation"): (
        "Superseded interim continuing-resolution entry.",
        "Superseded by P.L. 99-591 (Oct. 30, 1986).",
    ),
    ("FY1996", "P.L. 104-99", "110 Stat. 38", "Foreign Operations"): (
        "Superseded interim continuing-resolution entry.",
        "Superseded by P.L. 104-107 (Feb. 12, 1996).",
    ),
}

# Category C: 2 mid-century edge-case rows approved for removal in v1.1.0.
MID_CENTURY_REMOVALS: dict[tuple[str, str, str, str], tuple[str, str]] = {
    ("FY1951", "P.L. 81-759", "ch. I", "District of Columbia federal payment"): (
        "Duplicate District of Columbia federal-payment chapter inside the FY1951 omnibus.",
        "Standalone FY1951 District of Columbia act retained: P.L. 81-616 (July 18, 1950).",
    ),
    ("FY1975", "P.L. 93-322", "", "Special Energy Research and Development"): (
        "One-time non-recurring special energy R&D appropriations act outside recurring subcommittee bills.",
        "Removed for scope consistency with the 13 recurring FY1975 Appropriations subcommittee acts.",
    ),
}


def _read_regular_file_bytes(path: Path) -> bytes:
    """Read a regular non-symlink file once into memory before hashing and parsing."""
    try:
        info = os.lstat(path)
    except OSError as exc:
        raise FileNotFoundError(f"Input file is missing or unreadable: {path}") from exc
    if stat.S_ISLNK(info.st_mode):
        raise ValueError(f"Refusing to follow symlink input: {path}")
    if not stat.S_ISREG(info.st_mode):
        raise ValueError(f"Input path is not a regular file: {path}")
    return path.read_bytes()


def _serialize_csv_bytes(fieldnames: list[str], rows: list[dict[str, str]]) -> bytes:
    """Serialize rows as UTF-8 (no BOM) RFC 4180 CSV with QUOTE_ALL and CRLF."""
    buffer = io.StringIO()
    writer = csv.DictWriter(
        buffer,
        fieldnames=fieldnames,
        quoting=csv.QUOTE_ALL,
        lineterminator="\r\n",
    )
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


def _validate_destination_paths(output_path: Path, removals_path: Path, checksums_path: Path) -> None:
    """Reject colliding destination paths and existing symlinks or non-regular targets."""
    destinations = (output_path, removals_path, checksums_path)
    resolved = [path.resolve() for path in destinations]
    if len(set(resolved)) != len(destinations):
        raise ValueError("Output, removals, and checksums destination paths must be distinct.")
    for path in destinations:
        try:
            info = os.lstat(path)
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode):
            raise ValueError(f"Refusing to overwrite symlink destination: {path}")
        if not stat.S_ISREG(info.st_mode):
            raise ValueError(f"Destination path exists and is not a regular file: {path}")


def _stage_bytes(target_path: Path, payload: bytes) -> Path:
    """Write payload to a durable temporary file in target_path's parent directory."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        prefix=f".{target_path.name}.",
        suffix=".tmp",
        dir=target_path.parent,
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp_path, 0o644)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise
    return tmp_path


def _verify_staged_outputs(
    staged_output: Path,
    staged_removals: Path,
    staged_checksums: Path,
    expected_output_name: str,
    expected_sha256: str,
    expected_kept_count: int,
    expected_removed_count: int,
) -> None:
    """Re-read staged artifacts from disk to verify integrity before swapping."""
    out_bytes = staged_output.read_bytes()
    actual_sha = hashlib.sha256(out_bytes).hexdigest()
    if actual_sha != expected_sha256:
        raise ValueError(f"Staged output SHA-256 mismatch: {actual_sha} != {expected_sha256}")
    if out_bytes.startswith(b"\xef\xbb\xbf"):
        raise ValueError("Staged output unexpectedly contains a UTF-8 BOM.")

    with io.StringIO(out_bytes.decode("utf-8"), newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != EXPECTED_COLUMNS:
            raise ValueError(f"Staged output header mismatch: {reader.fieldnames}")
        kept_rows = list(reader)
    if len(kept_rows) != expected_kept_count:
        raise ValueError(f"Staged output row count mismatch: {len(kept_rows)} != {expected_kept_count}")

    with staged_removals.open("r", encoding="utf-8", newline="") as handle:
        rem_reader = csv.DictReader(handle)
        if rem_reader.fieldnames != REMOVAL_COLUMNS:
            raise ValueError(f"Staged removals header mismatch: {rem_reader.fieldnames}")
        rem_rows = list(rem_reader)
    if len(rem_rows) != expected_removed_count:
        raise ValueError(f"Staged removals row count mismatch: {len(rem_rows)} != {expected_removed_count}")

    expected_checksum_text = f"{expected_sha256}  {expected_output_name}\n"
    if staged_checksums.read_text(encoding="utf-8") != expected_checksum_text:
        raise ValueError("Staged CHECKSUMS.sha256 does not match staged output CSV.")


def _atomic_swap_with_rollback(replacements: list[tuple[Path, Path]]) -> None:
    """Swap staged temp files into final destinations; roll back all on any error."""
    backups: dict[Path, Path] = {}
    replaced: list[Path] = []
    created_new: list[Path] = []
    try:
        for _, dst in replacements:
            if dst.exists():
                backups[dst] = _stage_bytes(dst.with_name(f"{dst.name}.bak"), dst.read_bytes())

        for staged, dst in replacements:
            existed = dst in backups
            os.replace(staged, dst)
            if existed:
                replaced.append(dst)
            else:
                created_new.append(dst)
    except BaseException:
        for dst in reversed(replaced):
            backup = backups.get(dst)
            if backup is not None and backup.exists():
                os.replace(backup, dst)
        for dst in reversed(created_new):
            dst.unlink(missing_ok=True)
        raise
    finally:
        for staged, _ in replacements:
            staged.unlink(missing_ok=True)
        for backup in backups.values():
            backup.unlink(missing_ok=True)


def apply_corrections(
    input_path: Path,
    output_path: Path,
    removals_path: Path,
    checksums_path: Path,
    skip_input_hash_check: bool = False,
) -> dict[str, object]:
    """Filter the v1.0.0 roster to v1.1.1 and write corrected outputs atomically."""
    # --- Step 1: Validate destinations and read input snapshot once in memory ---
    # Reading once prevents TOCTOU changes between the checksum check and CSV parsing.
    # Input integrity check: enforces exact v1.0.0 SHA-256 unless explicitly bypassed for unit tests.
    _validate_destination_paths(output_path, removals_path, checksums_path)
    raw_bytes = _read_regular_file_bytes(input_path)
    if not raw_bytes:
        raise ValueError(f"Input file is empty: {input_path}")
    input_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    if not skip_input_hash_check and input_sha256 != EXPECTED_V100_SHA256:
        raise ValueError(
            f"Input SHA-256 mismatch: expected {EXPECTED_V100_SHA256}, got {input_sha256}"
        )
    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        raise ValueError(f"Input file unexpectedly contains a UTF-8 BOM: {input_path}")

    with io.StringIO(raw_bytes.decode("utf-8"), newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != EXPECTED_COLUMNS:
            raise ValueError(
                f"Input header mismatch: expected {EXPECTED_COLUMNS}, got {reader.fieldnames}"
            )
        rows = list(reader)
    if not rows:
        raise ValueError(f"Input CSV contains header only and zero data rows: {input_path}")
    for row in rows:
        if None in row or any(value is None for value in row.values()):
            raise ValueError(f"Malformed CSV row with wrong column count: {row}")

    # --- Step 2: Classify every row against the approved 51-row exclusion inventory ---
    # Category A uses a 3-tuple (funding_period, citation, division) because all 31 pre-1843
    # targets have division == "". Categories B and C use a 4-tuple adding jurisdiction
    # because FY1983, FY1984, and FY1987 share (funding_period, citation, division) values.
    # Check: every key must match exactly once with zero duplicates and zero missing targets.
    kept_rows: list[dict[str, str]] = []
    removed_rows: list[dict[str, str]] = []
    matched_pre: set[tuple[str, str, str]] = set()
    matched_modern: set[tuple[str, str, str, str]] = set()
    matched_mid: set[tuple[str, str, str, str]] = set()

    for row in rows:
        key3 = (row["funding_period"], row["citation"], row["division"])
        key4 = (row["funding_period"], row["citation"], row["division"], row["jurisdiction"])

        if key3 in PRE_1843_REMOVALS:
            if key3 in matched_pre:
                raise ValueError(f"Duplicate match for pre-1843 exclusion key: {key3}")
            matched_pre.add(key3)
            reason, note = PRE_1843_REMOVALS[key3]
            removed_rows.append(
                {**row, "removal_category": "pre_1843_partial_interim_or_addon", "reason": reason, "superseded_by_or_note": note}
            )
        elif key4 in MODERN_CR_REMOVALS:
            if key4 in matched_modern:
                raise ValueError(f"Duplicate match for modern CR exclusion key: {key4}")
            matched_modern.add(key4)
            reason, note = MODERN_CR_REMOVALS[key4]
            removed_rows.append(
                {**row, "removal_category": "modern_temporary_or_superseded_cr", "reason": reason, "superseded_by_or_note": note}
            )
        elif key4 in MID_CENTURY_REMOVALS:
            if key4 in matched_mid:
                raise ValueError(f"Duplicate match for mid-century exclusion key: {key4}")
            matched_mid.add(key4)
            reason, note = MID_CENTURY_REMOVALS[key4]
            removed_rows.append(
                {**row, "removal_category": "mid_century_duplicate_or_onetime", "reason": reason, "superseded_by_or_note": note}
            )
        else:
            kept_rows.append(row)

    missing_pre = sorted(set(PRE_1843_REMOVALS) - matched_pre)
    missing_modern = sorted(set(MODERN_CR_REMOVALS) - matched_modern)
    missing_mid = sorted(set(MID_CENTURY_REMOVALS) - matched_mid)
    if missing_pre or missing_modern or missing_mid:
        raise ValueError(
            f"Missing exclusion target rows: pre_1843={missing_pre}, "
            f"modern_cr={missing_modern}, mid_century={missing_mid}"
        )

    expected_removed = len(PRE_1843_REMOVALS) + len(MODERN_CR_REMOVALS) + len(MID_CENTURY_REMOVALS)
    if len(removed_rows) != expected_removed:
        raise ValueError(f"Expected {expected_removed} removed rows, got {len(removed_rows)}")

    # --- Step 3: Validate kept-row uniqueness and retained edge cases ---
    # Check: (funding_period, citation, division, jurisdiction) must be unique across kept rows,
    # and the five verified genuine acts flagged for retention must remain present.
    kept_keys = [
        (r["funding_period"], r["citation"], r["division"], r["jurisdiction"])
        for r in kept_rows
    ]
    if len(set(kept_keys)) != len(kept_rows):
        raise ValueError("Duplicate (funding_period, citation, division, jurisdiction) key in kept rows.")

    must_stay_checks = {
        "CY1789": any(r["funding_period"] == "CY1789" and r["citation"] == "Ch. 23, 1 Stat. 95" for r in kept_rows),
        "CY1795_Ch46": any(
            r["funding_period"] == "CY1795"
            and r["citation"] == "Ch. 46, 1 Stat. 438"
            and r["division"] == ""
            for r in kept_rows
        ),
        "H1843_6_rows": sum(1 for r in kept_rows if r["funding_period"] == "H1843") == 6,
        "FY1983_CJS": any(
            r["funding_period"] == "FY1983"
            and r["citation"] == "P.L. 97-377"
            and r["division"] == "96 Stat. 1866"
            and r["jurisdiction"] == "Commerce, Justice, State, and Judiciary"
            for r in kept_rows
        ),
        "FY1982_LegBranch": any(
            r["funding_period"] == "FY1982"
            and r["citation"] == "P.L. 97-51"
            and r["division"] == "95 Stat. 959"
            and r["jurisdiction"] == "Legislative Branch"
            for r in kept_rows
        ),
    }
    failed_must_stay = [name for name, ok in must_stay_checks.items() if not ok]
    if failed_must_stay:
        raise ValueError(f"Required retained edge cases missing: {failed_must_stay}")

    # --- Step 4: Stage, verify, and swap all three output files with rollback ---
    # Sequential os.replace() calls (atomic per file) with exception rollback preserve
    # pre-existing files byte-for-byte if staging, verification, or swapping fails.
    output_bytes = _serialize_csv_bytes(EXPECTED_COLUMNS, kept_rows)
    output_sha256 = hashlib.sha256(output_bytes).hexdigest()
    removals_bytes = _serialize_csv_bytes(REMOVAL_COLUMNS, removed_rows)
    checksums_bytes = f"{output_sha256}  {output_path.name}\n".encode("utf-8")

    staged_output: Path | None = None
    staged_removals: Path | None = None
    staged_checksums: Path | None = None
    try:
        staged_output = _stage_bytes(output_path, output_bytes)
        staged_removals = _stage_bytes(removals_path, removals_bytes)
        staged_checksums = _stage_bytes(checksums_path, checksums_bytes)

        _verify_staged_outputs(
            staged_output,
            staged_removals,
            staged_checksums,
            expected_output_name=output_path.name,
            expected_sha256=output_sha256,
            expected_kept_count=len(kept_rows),
            expected_removed_count=len(removed_rows),
        )
        _atomic_swap_with_rollback(
            [
                (staged_output, output_path),
                (staged_removals, removals_path),
                (staged_checksums, checksums_path),
            ]
        )
    except BaseException:
        for tmp in (staged_output, staged_removals, staged_checksums):
            if tmp is not None:
                tmp.unlink(missing_ok=True)
        raise

    return {
        "input_rows": len(rows),
        "input_sha256": input_sha256,
        "kept_rows": len(kept_rows),
        "removed_rows": len(removed_rows),
        "unique_citations": len({r["citation"] for r in kept_rows}),
        "output_bytes": len(output_bytes),
        "output_sha256": output_sha256,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Apply the approved v1.1.1 (2026-12-30) roster corrections to v1.0.0."
    )
    parser.add_argument("--input", type=Path, required=True, help="Path to v1.0.0 CSV.")
    parser.add_argument("--output", type=Path, required=True, help="Destination for corrected CSV.")
    parser.add_argument("--removals", type=Path, required=True, help="Destination for removals audit CSV.")
    parser.add_argument("--checksums", type=Path, required=True, help="Destination for CHECKSUMS.sha256.")
    parser.add_argument(
        "--skip-input-hash-check",
        action="store_true",
        help="Skip the pinned v1.0.0 SHA-256 check (for synthetic tests only).",
    )
    args = parser.parse_args(argv)
    summary = apply_corrections(
        input_path=args.input,
        output_path=args.output,
        removals_path=args.removals,
        checksums_path=args.checksums,
        skip_input_hash_check=args.skip_input_hash_check,
    )
    print(
        f"apply_corrections: kept {summary['kept_rows']} rows across "
        f"{summary['unique_citations']} unique citations "
        f"(removed {summary['removed_rows']}); sha256={summary['output_sha256']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
