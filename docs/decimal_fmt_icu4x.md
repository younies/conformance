# ICU4X decimal formatter and the CLDR decimal test data

*Draft, written by AI from a local run on 2026-12-11. Not yet reviewed.*

ICU4X matches 6,898 of the 7,140 rows it can run (96.6%). 242 rows differ. The other 1,785 rows are all scientific notation, which ICU4X does not support yet. Counting them, ICU4X matches 6,898 of 8,925 rows (77.3%).

ICU4X 2.4.0 and ICU4X `main` (`cb3017dc17`) give the same output on every row.

## What was run

- **Data**: the 3 TSV files in `common/testData/decimal` at CLDR `release-49`, copied to [testgen/icu79/decimal](../testgen/icu79/decimal). They are the same on CLDR `main`. 8,925 rows, 105 locales. The 9 core locales get 145 numbers each, and 96 more modern locales get 5 numbers each. The expected values come from ICU4J 79.1 ([cldr#6173](https://github.com/unicode-org/cldr/pull/6173)).
- **ICU4X**: release 2.4.0 from crates.io, and `main` at `cb3017dc17`, the same builds as in [currency_fmt_icu4x.md](currency_fmt_icu4x.md). Both carry CLDR 49.0.0 data.
- **Formatters**: `DecimalFormatter` for the standard format, `CompactDecimalFormatter` for short and long, and the experimental `PercentFormatter` for percent.
- **Pipeline**: the test generator, the test driver and the verifier of this repository, with a new test type `cldr_decimal_fmt`. The name `decimal_fmt` is already taken: the Rust executor runs it as `number_fmt`.
- **CLDR data for the causes**: the CLDR 49.0.0 JSON.

## Results by format

| Format | Rows | Match | Differ | Unsupported |
| :--- | ---: | ---: | ---: | ---: |
| Decimal | 1,785 | 1,785 (100.0%) | 0 | 0 |
| Compact short | 1,785 | 1,784 (99.9%) | 1 | 0 |
| Compact long | 1,785 | 1,783 (99.9%) | 2 | 0 |
| Percent | 1,785 | 1,546 (86.6%) | 239 | 0 |
| Scientific | 1,785 | 0 | 0 | 1,785 |
| **Total** | **8,925** | **6,898 (77.3%)** | **242** | **1,785** |

## Why rows differ

Every differing row is assigned to one cause.

| Rows | Cause | Checked against |
| ---: | :--- | :--- |
| 160 | Percent: the percent and minus signs come from `latn`, not from `arab` or `arabext` | ICU4X code, CLDR 49 JSON |
| 79 | Percent: digits are grouped like the decimal pattern, not like the percent pattern | ICU4X code, CLDR 49 JSON |
| 2 | Compact: the negative form of the `sw` patterns is not used | CLDR 49 JSON |
| 1 | Compact long: `sr-Latn` gets the root plural rules | ICU4X probe, CLDR 49 JSON |

### One example per cause

A string with invisible characters is shown as it is, then with escapes.

| Cause | Case | Expected (ICU4J) | ICU4X |
| :--- | :--- | :--- | :--- |
| Percent signs | `ar-EG` 1.2 | `١٢٠٪؜`, `١٢٠٪\u{061C}` | `١٢٠‎%‎`, `١٢٠\u{200E}%\u{200E}` |
| Percent signs | `fa` 1.2 | `۱۲۰٪` | `۱۲۰%` |
| Percent grouping | `bn` 1234565 | `১২৩,৪৫৬,৫০০%` | `১২,৩৪,৫৬,৫০০%` |
| Percent grouping | `ml` -1230.05 | `-123,005%` | `-1,23,005%` |
| Negative form | `sw` -1230.05, short | `elfu -1.2`, `elfu\u{00A0}-1.2` | `-elfu 1.2`, `-elfu\u{00A0}1.2` |
| Plural | `sr-Latn` -1230.05, long | `-1,2 hiljade` | `-1,2 hiljada` |

### Notes on the causes

- **Percent signs (160)**. `ar-EG` 145 (every percent row), `sd` 5, `fa` 5, `ps` 5. ICU4X's percent data generator reads the percent pattern and the symbols of `latn` only. Its code has a TODO that points to [icu4x#3838](https://github.com/unicode-org/icu4x/issues/3838), the issue about currency patterns that vary by numbering system. The digits and separators are right, because they come from `DecimalFormatter`, which follows the numbering system. In CLDR 49, `arab` (`ar-EG`, `sd`) has the percent sign `\u{066A}\u{061C}` and the minus sign `\u{061C}-`, and `arabext` (`fa`, `ps`) has `\u{066A}`. A probe gives the same with `-u-nu-arab`: `ar-u-nu-arab` -0.5 comes out as `\u{200E}-٥٠\u{200E}%\u{200E}`.
- **Percent grouping (79)**. `bn` 69, and 2 each for `kok`, `ml`, `mr`, `or` and `te`. `PercentFormatter` takes only the text before and after the number from CLDR's percent pattern. The digits come from a `DecimalFormatter`, so they are grouped like the decimal pattern `#,##,##0.###`. ICU4J groups like the percent pattern `#,##0%`. In CLDR 49, the percent pattern of the default numbering system of these 6 locales groups by 3, while their decimal pattern is `#,##,##0.###`. `hi`, `gu`, `ta` and the `latn` percent pattern of `bn` use `#,##,##0%`. So the CLDR data needs a look too, like the grouping questions in [CLDR-19628](https://unicode-org.atlassian.net/browse/CLDR-19628).
- **Negative form (2)**. The `sw` compact patterns for 1000 are `elfu 0;elfu -0` (short: with a no-break space). ICU4X puts the minus sign before the whole result. The currency report saw the same in `sw` compact currency.
- **Plural (1)**. In ICU4X, `sr-Latn` gets `other` for 1, 1.2 and 2, while `sr` gets `one`, `few` and `few`. In CLDR the parent of `sr-Latn` is `und`, and the plural rules are listed for `sr` only. A probe of the 31 locales whose CLDR parent is `und` and whose language has more than one plural form:
  - 20 get `other` for 1 while their language gets `one`, for example `sr-Latn`, `uz-Cyrl`, `az-Cyrl`, `bs-Cyrl` and `pa-Arab`. ICU4X 2.4.0 and `main` behave the same.
  - `kok-Latn` gets `one`, as its language does.
  - The executor reports the other 10 as unsupported locales.

  This also explains the one `sr-Latn` row in the currency report (`1 centralnoafrički franak` expected). A quick search found no ICU4X issue about it.

## Caveats

- **Scientific notation is not tested.** ICU4X has no scientific formatter yet ([icu4x#3983](https://github.com/unicode-org/icu4x/issues/3983)), so a fifth of the data is unsupported.
- **The tests state the precision.** The CLDR data was made with the ICU defaults: at most 6 fraction digits with half-even rounding, and compact rounding to 2 significant digits. ICU4X's `DecimalFormatter` and `PercentFormatter` show every digit they get, so the executor rounds with `Decimal::round_with_mode` and drops trailing zeros first. `CompactDecimalFormatter` rounds by itself, half-even.
- **`PercentFormatter` does not multiply by 100.** The executor multiplies with `multiply_pow10(2)`. That also shifts the zero padding of the parsed input (`0.0` becomes `000`), so the executor drops the leading zeros again. `PercentFormatter` is in `icu::experimental`.
- **ICU4J has its own data build.** The expected values come from ICU4J, which uses ICU's data, not the CLDR JSON that ICU4X uses. The causes above were checked against the CLDR 49.0.0 JSON.
- **Only default numbering systems.** No row has a `-u-nu-` keyword.
- **Inputs are Java doubles** such as `-5.0E12` and `1.0E-6`. `fixed_decimal` parses the exponent, so they are passed as they are.

## What this change adds

- Data and generator: [testgen/icu79/decimal](../testgen/icu79/decimal), [cldr_decimal_fmt.py](../testgen/generators/cldr_decimal_fmt.py)
- ICU4X executor code: [cldrdecimalfmt.rs](../executors/rust/src/cldrdecimalfmt.rs)
- Schemas: [schema/cldr_decimal_fmt](../schema/cldr_decimal_fmt)
- Small edits that register the test type
- It reuses the ICU4X 2.4 and `main` executors added for `currency_fmt`.

## Not done

- `cldr_decimal_fmt` is not in `run_config.json` or in CI.
- Only the ICU4X executor has `cldr_decimal_fmt`, and only from ICU4X 2.4. Older ICU4X executors report it as unsupported.
- Clippy was not run. The run used Rust 1.98.0.

Checks that were run: the schemas are valid, the generated data and the test output match them, and `rustfmt --check` is clean on the changed Rust files.

## How to rerun

<details>
<summary>Commands</summary>

```bash
# In testgen/
python3 testdata_gen.py --icu_versions icu79 --test_types cldr_decimal_fmt
# In the repository root
mkdir -p TEMP_DATA/testData TEMP_DATA/testOutput TEMP_DATA/testReports
cp -r testgen/icu79 TEMP_DATA/testData/
# Build one executor (2.4 or main). Needs Rust 1.88 or later.
cargo build --release --manifest-path executors/rust/2.4/Cargo.toml --target-dir executors/rust/target
# In testdriver/
python3 testdriver.py --icu_version icu79 --output_name icu79@icu4x_2_4 --exec rust \
  --test_type cldr_decimal_fmt --file_base ../TEMP_DATA --per_execution 100000 --ignore null
# In verifier/. The dashboard is TEMP_DATA/testReports/index.html.
python3 verifier.py --file_base ../TEMP_DATA --exec rust --test_type cldr_decimal_fmt --platform_order ICU4X
```

</details>
