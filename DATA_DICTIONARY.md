# Data Dictionary — `regular_appropriations_acts.csv`

**Release:** `v1.1.2` (`2026-12-30`)  
**Coverage:** `CY1789` through `FY2026` (`1789-09-29` to `2026-04-30`)  
**Dimensions:** `2,239` data rows (`2,240` lines including header) × `8` columns, covering `1,976` unique `citation` values

## File format and integrity

| Property | Value |
|:---------|:------|
| Encoding | UTF-8 (no BOM) |
| Format | RFC 4180 CSV, double-quoted fields, CRLF (`\r\n`) line endings |
| Size | `810,857` bytes |
| SHA-256 | `91ada02610fc44f01e0f7bd6575bcfb2e05c25f6ce052ccc9e0a44b0cc4a47c7` |

To verify the file locally from inside the `data/` directory:

```bash
shasum -a 256 -c CHECKSUMS.sha256
```

## Column specifications

| Column | Type | Non-blank / Blank | Description and valid values |
|:-------|:-----|:------------------|:-----------------------------|
| `funding_period` | string | `2,239` / `0` | Funding period covered by the act. Values follow three formats: `CY1789`–`CY1842` (`206` rows, calendar years, zero missing years), `H1843` (`6` rows, six-month transition from January 1 to June 30, 1843), and `FY1844`–`FY2026` (`2,027` rows, federal fiscal years). `FY2025` has `0` rows (see *Exclusions* below). |
| `act_name` | string | `2,239` / `0` | Short title where identified in the statute, or a descriptive name created by the author for acts without a short title. Distinguish this from `statutory_title` when quoting Congress's language. |
| `statutory_title` | string | `2,239` / `0` | Enacted title of the law, or the title/heading of the relevant division or part of a larger law. Always verify direct quotations against the GPO PDF linked in `govinfo_pdf`. |
| `citation` | string | `2,239` / `0` | Statutory citation: chapter and *Statutes at Large* volume/page (e.g., `Ch. 23, 1 Stat. 95`) for earlier laws, or public law number (e.g., `P.L. 119-86`) for modern laws. `1,976` unique values. |
| `division` | string | `317` / `1,922` | Locator within a larger enacted law (e.g., `Division E`, `ch. I`). Blank means the entry refers to the entire enacted law. |
| `enacted_date` | ISO date (`YYYY-MM-DD`) | `2,239` / `0` | Date the law was enacted. Spans `1789-09-29` (`Ch. 23, 1 Stat. 95`) through `2026-04-30` (`P.L. 119-86`). |
| `jurisdiction` | string | `2,239` / `0` | Principal subject or Appropriations subcommittee jurisdiction (`123` distinct values reflecting historical committee and bill-family changes from 1789 through 2026). An act may also fund activities outside its primary jurisdiction label. |
| `govinfo_pdf` | URL | `2,239` / `0` | Direct link to the official GPO GovInfo PDF for the enacted law. Use `citation` and `division` to locate the relevant act inside multi-act PDFs. |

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

No other `citation` spans multiple `funding_period` values. Counting total rows (`2,239`) therefore counts these five laws twice. Deduplicate on `citation` when counting unique enacted statutes (`1,976`).

### 3. Intentional exclusions

- **River and Harbor bills:** Excluded following House precedent distinguishing them from general appropriation bills.
- **Standalone supplemental, deficiency, and continuing appropriations:** Excluded so the roster tracks regular annual appropriations for upcoming fiscal years.
- **`v1.1.0`/`v1.1.1` removals (`51` rows):** Removed `31` pre-1843 partial, interim, and first-quarter acts (with `v1.1.1` correcting the CY1795 military pairing by removing interim advance `Ch. 6, 1 Stat. 404` and restoring full-year act `Ch. 46, 1 Stat. 438`), `18` modern temporary or superseded interim continuing-resolution entries (`FY1981`–`FY1987`, `FY1996`), and `2` mid-century edge cases (`FY1951` `P.L. 81-759`, `ch. I` duplicate DC federal-payment chapter and `FY1975` `P.L. 93-322` one-time special energy R&D act). Every removed row and its reason are documented in [`corrections/removals_2026-12-30.csv`](corrections/removals_2026-12-30.csv) and [`CHANGELOG.md`](CHANGELOG.md). The prior releases remain archived at Git tags `v1.0.0` (`2,290` rows, `2,014` laws) and `v1.1.0` (`2,239` rows, `1,976` laws).
- **`FY2025` has zero rows:** Congress funded federal agencies for FY2025 via a full-year continuing resolution ([P.L. 119-4](https://www.govinfo.gov/content/pkg/PLAW-119publ4/html/PLAW-119publ4.htm)) that referenced prior-year acts rather than reproducing the full text of regular appropriations acts.

### 4. Historical completeness caveat

Surviving historical records and reference sources vary across eras. A missing entry for a given year or subject does not by itself prove Congress provided no funding for that activity.
