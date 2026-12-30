# Changelog

All notable changes to the *Regular Appropriations Acts, 1789–2026* roster will be documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and releases use [Semantic Versioning](https://semver.org/spec/v2.0.0.html):
- **Major** (`2.0.0`): Breaking changes to column names, file format, or inclusion scope.
- **Minor** (`1.1.0`): New fiscal years added, or batches of newly identified/reclassified acts.
- **Patch** (`1.0.1`): Typo fixes, corrected dates/citations, or repaired GovInfo links.

## [1.1.2] - 2026-12-30

### Changed
- Archival metadata release to trigger Zenodo DOI minting after enabling GitHub–Zenodo integration. The dataset (`data/regular_appropriations_acts.csv`, `2,239` entries across `1,976` unique enacted laws, `810,857` bytes, SHA-256 `91ada02610fc44f01e0f7bd6575bcfb2e05c25f6ce052ccc9e0a44b0cc4a47c7`) and removals log are byte-identical to `v1.1.1`.

## [1.1.1] - 2026-12-30

### Fixed
- Swapped the `CY1795` military appropriations act pairing in `data/regular_appropriations_acts.csv` and `corrections/removals_2026-12-30.csv` after re-reading the enacted *Statutes at Large* text in `STATUTE-1`:
  - **Removed `Ch. 6, 1 Stat. 404` (`1794-12-31`):** § 1 reimburses `$1,122,569.01` for the 1794 militia expedition to western Pennsylvania, and § 2 provides a one-sentence `$500,000` lump-sum interim advance *"towards defraying the expense of the military establishment, for the year one thousand seven hundred and ninety-five."*
  - **Restored `Ch. 46, 1 Stat. 438` (`1795-03-03`):** § 1 appropriates `$1,469,439.29` across 16 itemized Army accounts explicitly *"including the appropriation of five hundred thousand dollars, made for the military establishment for the year one thousand seven hundred and ninety-five, by an act of the present session"*, alongside Gen. Morgan's militia detachment (§ 2), the reappropriated 1794 Naval surplus (§ 3), and 1795 military pensions and presidential contingencies (§ 4).
- Total counts remain unchanged at **`2,239` entries across `1,976` unique enacted laws** (`810,857` bytes; SHA-256 `91ada02610fc44f01e0f7bd6575bcfb2e05c25f6ce052ccc9e0a44b0cc4a47c7`). `scripts/apply_corrections.py` now includes a retention guard for `CY1795` `Ch. 46, 1 Stat. 438`, and `tests/test_apply_corrections.py` verifies both the kept and removed `CY1795` rows.
- The prior `v1.1.0` release (`2,239` rows, `1,976` laws, SHA-256 `afa8b97362aa89936787d8205bc2ddc7d2f8fc5abbf864e4c68a5fe33acf2c0e`) remains preserved at Git tag `v1.1.0`.

## [1.1.0] - 2026-12-30

### Removed
- Removed `51` entries spanning `43` distinct `citation` values (`38` laws removed completely; `5` omnibus/multi-act laws—`P.L. 81-759`, `P.L. 97-51`, `P.L. 97-377`, `P.L. 98-473`, and `P.L. 99-190`—retain other entries) from `data/regular_appropriations_acts.csv`, reducing the roster from `2,290` entries across `2,014` laws to **`2,239` entries across `1,976` unique enacted laws** (`810,946` bytes; SHA-256 `afa8b97362aa89936787d8205bc2ddc7d2f8fc5abbf864e4c68a5fe33acf2c0e`).
  - **Pre-1843 partial, interim, first-quarter, and add-on acts (`31` rows, `CY1795`–`CY1842`):** Partial (`17` "partial", `7` "in part") acts, the `CY1795` follow-on act (`Ch. 46, 1 Stat. 438`), the `CY1826` congressional interim act (`Ch. 1, 4 Stat. 137`), and five first-quarter `CY1829` bridge acts (`Ch. 114, 117, 118, 123`, and `Ch. 1, 4 Stat.`).
  - **Modern temporary or superseded interim continuing-resolution entries (`18` rows, `FY1981`–`FY1987`, `FY1996`):** The temporary `FY1981` Legislative Branch CR (`P.L. 96-536`, `94 Stat. 3167`, expired June 5, 1981 under § 102(c) and extended by `P.L. 97-12` § 401), plus `17` interim CR entries superseded by or duplicating standalone/full-year acts (`FY1982`: `5`; `FY1983`: `2`; `FY1984`: `2`; `FY1985`: `1`; `FY1986`: `1`; `FY1987`: `5`; `FY1996`: `1`).
  - **Mid-century duplicate and one-time acts (`2` rows):** `FY1951` `P.L. 81-759`, `ch. I` (duplicate District of Columbia federal-payment chapter alongside standalone `P.L. 81-616`) and `FY1975` `P.L. 93-322` (one-time Special Energy Research and Development Appropriation Act outside recurring subcommittee bills).

### Added
- `corrections/removals_2026-12-30.csv`: machine-readable audit table containing all `51` removed rows with their original eight columns plus `removal_category`, `reason`, and `superseded_by_or_note`.
- `scripts/apply_corrections.py`: deterministic standard-library filter script reproducing `v1.1.0` from `v1.0.0`.
- `tests/test_apply_corrections.py`: unit and integration tests covering input integrity, exact-once matching, atomic rollback, and output verification.

### Retained edge cases (verified)
- `CY1789` (`Ch. 23, 1 Stat. 95`) and `H1843` (`6` six-month transition rows): genuine enacted regular appropriations acts retained in the roster.
- `FY1983` `P.L. 97-377`, Commerce, Justice, State, and Judiciary (`96 Stat. 1866`, § 101(d)): verified from the *Statutes at Large* PDF as enacted *"as if such Act had been enacted into law"* with full FY1983 appropriations.
- `FY1982` `P.L. 97-51`, Legislative Branch (`95 Stat. 959`): final enacted full-year Legislative Branch act (Oct. 1, 1981). Only the HUD–Independent Agencies row in `P.L. 97-51` (`95 Stat. 961`) was removed as superseded.

### Archival access
- The original December 17, 2026 release (`2,290` rows, `2,014` laws, SHA-256 `a6f415b2592fd7ca57afd132059965d8a601376a7a18e7e3f0e972ee7e5cb60d`) remains preserved at Git tag `v1.0.0` (`git show v1.0.0:data/regular_appropriations_acts.csv`).

## [1.0.0] - 2026-12-17

### Added
- Initial archival release of `data/regular_appropriations_acts.csv` matching the roster published on https://www.kevinmcnellis.com/regular-appropriations/.
- Coverage: `2,290` entries covering `2,014` unique enacted laws from `CY1789` (`1789-09-29`, `Ch. 23, 1 Stat. 95`) through `FY2026` (`2026-04-30`, `P.L. 119-86`).
- File integrity fingerprint (`data/CHECKSUMS.sha256`): `a6f415b2592fd7ca57afd132059965d8a601376a7a18e7e3f0e972ee7e5cb60d`.
- Companion documentation: `README.md`, `DATA_DICTIONARY.md`, `LICENSE` (CC BY 4.0), `CITATION.cff`, `.zenodo.json`, and GitHub correction-report issue template.
