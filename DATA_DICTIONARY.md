# Data Dictionary — `regular_appropriations_acts.csv`

**Release:** `v1.0.0` (`2026-12-17`)  
**Coverage:** `CY1789` through `FY2026` (`1789-09-29` to `2026-04-30`)  
**Dimensions:** `2,290` data rows (`2,291` lines including header) × `8` columns, covering `2,014` unique `citation` values

## File format and integrity

| Property | Value |
|:---------|:------|
| Encoding | UTF-8 (no BOM) |
| Format | RFC 4180 CSV, double-quoted fields, CRLF (`\r\n`) line endings |
| Size | `827,616` bytes |
| SHA-256 | `a6f415b2592fd7ca57afd132059965d8a601376a7a18e7e3f0e972ee7e5cb60d` |

To verify the file locally from inside the `data/` directory:

```bash
shasum -a 256 -c CHECKSUMS.sha256
```

## Column specifications

| Column | Type | Non-blank / Blank | Description and valid values |
|:-------|:-----|:------------------|:-----------------------------|
| `funding_period` | string | `2,290` / `0` | Funding period covered by the act. Values follow three formats: `CY1789`–`CY1842` (`237` rows, calendar years, zero missing years), `H1843` (`6` rows, six-month transition from January 1 to June 30, 1843), and `FY1844`–`FY2026` (`2,047` rows, federal fiscal years). `FY2025` has `0` rows (see *Exclusions* below). |
| `act_name` | string | `2,290` / `0` | Short title where identified in the statute, or a descriptive name created by the author for acts without a short title. Distinguish this from `statutory_title` when quoting Congress's language. |
| `statutory_title` | string | `2,290` / `0` | Enacted title of the law, or the title/heading of the relevant division or part of a larger law. Always verify direct quotations against the GPO PDF linked in `govinfo_pdf`. |
| `citation` | string | `2,290` / `0` | Statutory citation: chapter and *Statutes at Large* volume/page (e.g., `Ch. 23, 1 Stat. 95`) for earlier laws, or public law number (e.g., `P.L. 119-86`) for modern laws. `2,014` unique values. |
| `division` | string | `336` / `1,954` | Locator within a larger enacted law (e.g., `Division E`, `ch. I`). Blank means the entry refers to the entire enacted law. |
| `enacted_date` | ISO date (`YYYY-MM-DD`) | `2,290` / `0` | Date the law was enacted. Spans `1789-09-29` (`Ch. 23, 1 Stat. 95`) through `2026-04-30` (`P.L. 119-86`). |
| `jurisdiction` | string | `2,290` / `0` | Principal subject or Appropriations subcommittee jurisdiction (`128` distinct values reflecting historical committee and bill-family changes from 1789 through 2026). An act may also fund activities outside its primary jurisdiction label. |
| `govinfo_pdf` | URL | `2,290` / `0` | Direct link to the official GPO GovInfo PDF for the enacted law. Use `citation` and `division` to locate the relevant act inside multi-act PDFs. |

## Row grain and edge cases

Each row represents **one regular annual appropriations act for one funding period**. As a result, rows do not always map one-to-one with enacted public laws.

### 1. Omnibus and consolidated laws (many rows, one citation)

When Congress packages multiple regular appropriations acts into a single enacted law, each regular act appears on its own row sharing the same `citation` and `enacted_date`, distinguished by `division` and `jurisdiction`. For example, in `FY2026`, the 12 regular appropriations acts were enacted across four public laws, producing 12 rows.

### 2. Laws spanning two funding periods (one citation, two rows)

During the 1843 shift in the start of the federal fiscal year from January 1 to July 1, **five laws** appropriated funds for both the six-month transition period (`H1843`, January–June 1843) and the full fiscal year ending June 30, 1844 (`FY1844`). Each of those five laws appears twice—once under `H1843` and once under `FY1844`—so researchers searching either period find it:

1. `Ch. 27, 5 Stat. 598`
2. `Ch. 52, 5 Stat. 604`
3. `Ch. 70, 5 Stat. 607`
4. `Ch. 80, 5 Stat. 612`
5. `Ch. 83, 5 Stat. 615`

No other `citation` spans multiple `funding_period` values. Counting total rows (`2,290`) therefore counts these five laws twice. Deduplicate on `citation` when counting unique enacted statutes (`2,014`).

### 3. Intentional exclusions

- **River and Harbor bills:** Excluded following House precedent distinguishing them from general appropriation bills.
- **Standalone supplemental, deficiency, and continuing appropriations:** Excluded so the roster tracks regular annual appropriations for upcoming fiscal years.
- **`FY2025` has zero rows:** Congress funded federal agencies for FY2025 via a full-year continuing resolution ([P.L. 119-4](https://www.govinfo.gov/content/pkg/PLAW-119publ4/html/PLAW-119publ4.htm)) that referenced prior-year acts rather than reproducing the full text of regular appropriations acts.

### 4. Historical completeness caveat

Surviving historical records and reference sources vary across eras. A missing entry for a given year or subject does not by itself prove Congress provided no funding for that activity.
