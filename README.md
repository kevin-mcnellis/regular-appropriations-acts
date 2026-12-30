# Regular Appropriations Acts, 1789–2026

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25803132.svg)](https://doi.org/10.5281/zenodo.25803132)

The goal of this roster is to provide an authoritative list of the annual appropriations acts enacted since the First Congress through fiscal year 2026. This version is 1.1.2, released December 30, 2026, at [kevinmcnellis.com/regular-appropriations](https://www.kevinmcnellis.com/regular-appropriations/). The original December 17, 2026 release remains archived at tag [`v1.0.0`](https://github.com/kevin-mcnellis/regular-appropriations-acts/tree/v1.0.0).

The catalog contains 2,239 entries for 1,976 annual appropriations laws, and each entry links to the official statutory text of each act from the Government Publishing Office's (GPO) GovInfo.

## What is in this repository

The roster can be accessed at [`data/regular_appropriations_acts.csv`](data/regular_appropriations_acts.csv). [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md) explains the column formats, row counts, and edge cases, and [`CHANGELOG.md`](CHANGELOG.md) tracks changes across releases. [`corrections/removals_2026-12-30.csv`](corrections/removals_2026-12-30.csv) lists every row removed between `v1.0.0` and `v1.1.2` with its category and rationale, and [`scripts/apply_corrections.py`](scripts/apply_corrections.py) reproduces `v1.1.2` deterministically from `v1.0.0` (verified by [`tests/test_apply_corrections.py`](tests/test_apply_corrections.py)). [`LICENSE`](LICENSE) states the reuse terms, and [`CITATION.cff`](CITATION.cff) supplies citation metadata for GitHub. The [`data/CHECKSUMS.sha256`](data/CHECKSUMS.sha256) file can be used to verify that the CSV has not changed.

To reproduce `v1.1.2` from the archived `v1.0.0` tag:

```bash
git show v1.0.0:data/regular_appropriations_acts.csv > /tmp/regular_appropriations_acts_v1.0.0.csv
python3 scripts/apply_corrections.py \
  --input /tmp/regular_appropriations_acts_v1.0.0.csv \
  --output data/regular_appropriations_acts.csv \
  --removals corrections/removals_2026-12-30.csv \
  --checksums data/CHECKSUMS.sha256
python3 -m unittest discover -s tests
```

## Columns

| Column | Definition |
|:-------|:------------------|
| `funding_period` | The calendar year (`CY`), six-month 1843 transition (`H1843`), or fiscal year (`FY`) the act funded. |
| `act_name` | The short title, where identified, or a descriptive name I created. |
| `statutory_title` | The title of the law or the title or heading of the relevant part of a larger law. |
| `citation` | The chapter and *Statutes at Large* citation or the public law number. |
| `division` | Where to find an act within a larger law. A blank means the entry is the entire enacted law. |
| `enacted_date` | The date the law was enacted, in year-month-day order (`YYYY-MM-DD`). |
| `jurisdiction` | The principal subject of the appropriation. An act may fund other activities as well. |
| `govinfo_pdf` | A link to the official GPO PDF. Use the citation and division to locate the act. |

The file separates the name I use to identify an act from the title Congress enacted. If you plan to quote a law, check the original page in the linked GPO PDF.

## How I built the roster

Starting from GPO's *Statutes at Large* and public law files, I combined automated screening, large language models, and manual review to identify regular annual appropriations acts. For fiscal year 1922 onward, I used House and Senate Appropriations subcommittee jurisdictions, which changed repeatedly over the past century. Before fiscal year 1922, Congress spread annual spending bills across several committees, so I relied on Volume IV of *Hinds' Precedents of the House of Representatives* ([section 3553](https://www.govinfo.gov/content/pkg/GPO-HPREC-HINDS-V4/pdf/GPO-HPREC-HINDS-V4.pdf#page=383) and [section 3900](https://www.govinfo.gov/content/pkg/GPO-HPREC-HINDS-V4/pdf/GPO-HPREC-HINDS-V4.pdf#page=617)) to identify the recurring general appropriation bills. I also cross-checked candidate laws against the post-session statements of appropriations compiled by congressional officials, such as the [House Clerk's report for the first session of the 29th Congress](https://www.govinfo.gov/content/pkg/SERIALSET-00486_00_00-020-0228-0000/pdf/SERIALSET-00486_00_00-020-0228-0000.pdf), and against Treasury's annual accounts of receipts and expenditures where available.

Following House precedent, the roster excludes the River and Harbor bill. It also excludes laws that provided only supplemental, deficiency, or temporary continuing appropriations. When a continuing resolution reproduced the full text of a regular act, I included that act. When it simply continued funding by referring to an earlier law, I did not count the earlier act again. As a result, FY2025 has no rows even though Congress funded the government through a full-year continuing resolution ([P.L. 119-4](https://www.govinfo.gov/content/pkg/PLAW-119publ4/html/PLAW-119publ4.htm)).

Each row covers one regular appropriations act for one funding period, so rows and enacted laws do not always match one-to-one. When Congress packages multiple regular bills into a single law, each act gets its own row with its division noted. In FY2026, for example, Congress enacted the 12 regular acts across four public laws. A single law can also appear more than once. Five laws enacted during the 1843 shift in the start of the federal fiscal year funded both the six-month transition period (`H1843`) and the full fiscal year ending June 30, 1844 (`FY1844`), so each appears twice. [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md) lists all five citations.

Because surviving historical records and reference sources vary by year, a missing entry alone cannot establish that Congress provided no funding for an activity.

## Citation, license, and use

This is version 1.1.2 (2026-12-30). To cite the roster: Kevin McNellis, *Regular Appropriations Acts, 1789–2026* (Version 1.1.2, 2026-12-30), Zenodo, https://doi.org/10.5281/zenodo.25803132 (also available at https://www.kevinmcnellis.com/regular-appropriations/). That DOI always resolves to the latest version; the version-specific DOI for `v1.1.2` is https://doi.org/10.5281/zenodo.25803133. See [`CHANGELOG.md`](CHANGELOG.md) for the summary of changes since [`v1.0.0`](https://github.com/kevin-mcnellis/regular-appropriations-acts/tree/v1.0.0) (2026-12-17).

The roster compilation and documentation in this repository are licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/). The underlying federal statutes linked in the file are U.S. government works in the public domain (`17 U.S.C. § 105`).

This public release covers the regular-act roster and methodology only. The underlying parsed text corpus, cross-year sentence comparisons, and bill-comparison tools are maintained separately. For custom legislative history research, bill comparisons, or institutional inquiries, see [Work With Me](https://www.kevinmcnellis.com/work-with-me.html).

This roster is my independent research, provided as-is for research and informational purposes. It is not legal advice and does not substitute for the official *Statutes at Large* or *Public Laws*.

## Corrections

This roster is a working inventory, and I welcome corrections. You can open an issue using the [correction report template](.github/ISSUE_TEMPLATE/correction.md) or contact me at https://www.kevinmcnellis.com/contact.html. I record confirmed changes in [`CHANGELOG.md`](CHANGELOG.md) and publish them in new versioned releases.
