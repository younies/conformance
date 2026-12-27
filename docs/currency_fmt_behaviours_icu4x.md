# ICU4X currency formatter and the CLDR currency behaviours

*Draft, written by AI from a local run on 2026-12-27. Not yet reviewed.*

ICU4X `main` passes 154 of the 178 tests from the CLDR currency behaviours (86.5%). 18 tests differ, and 6 need an option that the formatter does not have. The release 2.4.0 passes 135 (75.8%).

## What was run

- **Data**: `behaviours.tsv` from the draft [younies/cldr#27](https://github.com/younies/cldr/pull/27) (`b43d477188`), copied to [testgen/icu79/currency/behaviours](../testgen/icu79/currency/behaviours). It has 192 test inputs for 113 behaviours of UTS #35 currency formatting. An LLM prompt extracted the behaviours from the spec, and no person has reviewed them yet.
- **Tests**: the 178 lines whose ICU4J 79.1 value follows the behaviour (status `ok`). They cover 107 behaviours. The other 14 lines are flagged in the data and are not tests. They are run on the side, see below.
- **ICU4X**: release 2.4.0 from crates.io, and `main` at `b7d4019264`. Both carry CLDR 49.0.0 data.
- **Pipeline**: the test generator, the test driver and the verifier of this repository, with a new test type `currency_fmt_behaviours`.
- **Inputs**: each input goes to ICU4X as the data states it. The `cf` and `nu` keywords stay in the locale, as in `en-US-u-cf-account`.

## Results

| ICU4X | Tests | Pass | Differ | Unsupported |
| :--- | ---: | ---: | ---: | ---: |
| 2.4.0 | 178 | 135 (75.8%) | 29 | 14 |
| `main` (`b7d4019264`) | 178 | 154 (86.5%) | 18 | 6 |

- A test is unsupported when ICU4X has no option for one of its inputs.
- By behaviour, on `main`: 87 of the 107 behaviours pass all their tests, 15 have a test that differs, and 5 have an unsupported test.

## Why tests differ on `main`

Every differing test is assigned to one cause. A string with invisible characters is shown as it is, then with escapes.

| Tests | Cause | Example | Expected (ICU4J) | ICU4X `main` |
| ---: | :--- | :--- | :--- | :--- |
| 6 | The `cf` keyword of the locale is not read | `en-US-u-cf-account` USD -3.27 | `($3.27)` | `-$3.27` |
| 3 | Name: the locale's `unitPattern` is not used | `ro` JPY 20, name | `20 de yeni japonezi` | `20 yeni japonezi` |
| 2 | Ties: ICU4X rounds half-expand, UTS #35 half-even | `en` USD 1.125 | `$1.12` | `$1.13` |
| 2 | The plus sign is not put where the pattern has the minus sign | `de-CH` CHF 3.12, plus sign | `CHF+3.12` | `+CHF 3.12`, `+CHF\u{00A0}3.12` |
| 1 | The grouping sizes come from the decimal pattern | `ml` INR 1234567.5 | `₹1,234,567.50` | `₹12,34,567.50` |
| 1 | A symbol that ends with a combining mark counts as no letter | `kn` RON 12000, narrow symbol, compact | `ಲೀ 12ಸಾ`, `ಲೀ\u{00A0}12ಸಾ` | `ಲೀ12ಸಾ` |
| 1 | The pattern of one currency is not read | `en-150` EUR 1234.5 | `€1,234.50` | `1,234.50 €`, `1,234.50\u{00A0}€` |
| 1 | Compact: the decimal separator of one currency is not used | `et` EEK 1200000, compact | `1.2 mln kr`, `1.2\u{00A0}mln\u{00A0}kr` | `1,2 mln kr`, `1,2\u{00A0}mln\u{00A0}kr` |
| 1 | An empty symbol is formatted without the currency | `pt-CV` CVE 12345.5 | `12 345$50 ​`, `12\u{00A0}345$50\u{00A0}\u{200B}` | `12 345$50`, `12\u{00A0}345$50` |

- **`cf` keyword (6)**. `CurrencyFormatterPreferences` reads the numbering system and no other keyword, so `-u-cf-account` gives the standard format. With `CurrencySign::Accounting` set by the caller in place of the keyword, all 6 tests give the expected value.
- **Name (3)**. The name constructors load the unit pattern with a default request, so every locale gets root's `{0} {1}`. `ro` has `{0} de {1}` for the count `other`, and `si` has `{1}{0}`. The draft [icu4x#9055](https://github.com/unicode-org/icu4x/pull/9055) is about this.
- **Ties (2)**. ICU4X rounds the amount half-expand. The tests are 1.125 USD and, with the cash increment 0.05 of CAD, 0.125 CAD. The two other tie tests (1.375 and 0.375) pass: both modes round them up.
- **Plus sign (2)**. In ICU4X the sign display is a setting of the input value. For a positive amount with a plus sign, ICU4X puts the sign in front of the positive pattern. UTS #35 puts it where the negative subpattern has the minus sign: after the symbol in `de-CH`, and after the right-to-left mark in `ar`. The two `en` tests with a plus sign pass.
- **Grouping sizes (1)**. ICU4X groups a currency amount with the grouping sizes of the decimal pattern. `ml` has `#,##,##0.###` for decimals and `¤#,##0.00` for currencies. In the CLDR 49.0.0 JSON, 5 of 657 locales have other grouping sizes in the two patterns of their default numbering system: `ml`, `mr`, `or`, `ta`, `ta-LK`.
- **Combining mark (1)**. The narrow symbol of RON in `kn` is `ಲೀ`: a letter (U+0CB2) and a combining mark (U+0CC0). UTS #35 counts a letter with its combining marks as a letter, so the pattern with the no-break space applies. ICU4X checks the last character alone, and its data generator has a TODO for this. The CLDR 49.0.0 JSON has 79 symbols that end this way, in 6 locales (63 in `brx`).
- **Pattern of one currency (1)**. `en_150` has `<pattern>¤#,##0.00</pattern>` for EUR. ICU4X does not read the pattern of a currency ([icu4x#5480](https://github.com/unicode-org/icu4x/issues/5480)).
- **Compact decimal separator (1)**. `et` has the decimal separator `.` for EEK. ICU4X uses it in the standard format, where the test passes, and not in the compact format ([icu4x#8454](https://github.com/unicode-org/icu4x/issues/8454)).
- **Empty symbol (1)**. The symbol of CVE in `pt_CV` is U+200B. ICU4J formats with it, so its value ends with a no-break space and U+200B. ICU4X treats it as no symbol and uses the `noCurrency` pattern. This is a choice in ICU4X, and [CLDR-19771](https://unicode-org.atlassian.net/browse/CLDR-19771) is about that trailing space.

## Inputs without an ICU4X option

6 tests set the number of fraction or significant digits, for example `$12` for 12 USD with 0 fraction digits. `CurrencyFormatter` sets the fraction digits from the currency, also when the input value has others, and `CurrencyFormatterOptions` has no field for them. Its two fields on `main` are the sign (standard or accounting) and the usage (standard or cash).

## 2.4.0 against `main`

19 tests pass on `main` and not on 2.4.0. No test passes on 2.4.0 only.

- **10**: `currencyDecimal` and `currencyGroup` of the locale (`fr-CH`, `de-AT`).
- **2**: the ISO code where CLDR gives it as the symbol (`fr` JPY, `pt-CV` PTE).
- **7**: cash rounding, which 2.4.0 has no option for. An eighth cash test runs on `main` and differs, as a tie.

## The 14 flagged lines

These lines have no ICU4J value to test against. In 8 the ICU4J value does not follow the behaviour, in 3 the spec can be read both ways, and for 3 ICU4J has no API. ICU4X `main` was run on them outside the tests:

- **The behaviour's value (5)**: the three cash lines, and the two lines about the space between the symbol and the number (`km` CHF, `en-ZA` ZAR).
- **The ICU4J value (3)**: a four-digit compact amount without a group separator (`ja` JPY, `de` EUR), and the no-break space after `Rp` (`id` IDR).
- **Another value (2)**: `ta` INR has the grouping sizes of the decimal pattern, the cause above. `fr` EUR has the `cf` keyword, and with `CurrencySign::Accounting` in its place ICU4X gives the behaviour's value, `(1 234,50)`, `(1\u{202F}234,50)`.
- **Nothing (4)**: ICU4X has no compact formatter without a currency, and no option for `currencyPatternAppendISO`.

<details>
<summary>The 14 lines</summary>

Line is the line of `behaviours.tsv`. The value of the behaviour is from the description of younies/cldr#27.

| Line | Input | ICU4J | Behaviour | ICU4X `main` | ICU4X gives |
| ---: | :--- | :--- | :--- | :--- | :--- |
| 17 | `ja` JPY 1200, compact | `￥1200` | `￥1,200` | `￥1200` | the ICU4J value |
| 21 | `km` CHF 12000, compact | `12 ពាន់CHF`, `12\u{00A0}ពាន់CHF` | `12 ពាន់ CHF`, `12\u{00A0}ពាន់\u{00A0}CHF` | `12 ពាន់ CHF`, `12\u{00A0}ពាន់\u{00A0}CHF` | the behaviour's value |
| 23 | `id` IDR 12000, compact | `Rp 12 rb`, `Rp\u{00A0}12\u{00A0}rb` | `Rp12 rb`, `Rp12\u{00A0}rb` | `Rp 12 rb`, `Rp\u{00A0}12\u{00A0}rb` | the ICU4J value |
| 31 | `de` EUR 1200, compact | `1200 €`, `1200\u{00A0}€` | `1.200 €`, `1.200\u{00A0}€` | `1200 €`, `1200\u{00A0}€` | the ICU4J value |
| 50 | `en-ZA` ZAR 12.5 | `R 12,50`, `R\u{00A0}12,50` | `R12,50` | `R12,50` | the behaviour's value |
| 53 | `ta` INR 1234567.5, noCurrency | ` 1,234,567.50`, `\u{00A0}1,234,567.50` | `1,234,567.50` | `12,34,567.50` | another value |
| 54 | `fr` EUR -1234.5, noCurrency, `cf` account | `(1 234,50 )`, `(1\u{202F}234,50\u{00A0})` | `(1 234,50)`, `(1\u{202F}234,50)` | `-1 234,50`, `-1\u{202F}234,50` | another value |
| 55 | `fr` EUR 12000, noCurrency, compact | `12 k `, `12\u{00A0}k\u{00A0}` | `12 k`, `12\u{00A0}k` |  | nothing: no constructor |
| 56 | `en` USD 1432, append ISO | none | `$1,432.00 USD`, `$1,432.00\u{00A0}USD` |  | nothing: no option |
| 57 | `hi` USD 1432, append ISO | none | `USD $1,432.00` |  | nothing: no option |
| 58 | `de` CAD 1432, narrow symbol, append ISO | none | `1.432,00 $ CAD`, `1.432,00\u{00A0}$\u{00A0}CAD` |  | nothing: no option |
| 180 | `en` DKK 1.3, cash | `DKK 1.5`, `DKK\u{00A0}1.5` | `DKK 1.50`, `DKK\u{00A0}1.50` | `DKK 1.50`, `DKK\u{00A0}1.50` | the behaviour's value |
| 181 | `en` HUF 1233, cash | `HUF 1,235.0`, `HUF\u{00A0}1,235.0` | `HUF 1,235`, `HUF\u{00A0}1,235` | `HUF 1,235`, `HUF\u{00A0}1,235` | the behaviour's value |
| 182 | `en` MRU 1.33, cash | `MRU 1.4`, `MRU\u{00A0}1.4` | `MRU 1.40`, `MRU\u{00A0}1.40` | `MRU 1.40`, `MRU\u{00A0}1.40` | the behaviour's value |

</details>

## Found on the way

- **The open ICU4X drafts.** With [icu4x#9055](https://github.com/unicode-org/icu4x/pull/9055) (`709be99191`) the 3 name tests pass: 157 of 178. [icu4x#9056](https://github.com/unicode-org/icu4x/pull/9056) (`a7ee7e886b`), on top of it, changes no test. On the flagged lines it changes two values, both where the spec can be read both ways: `km` CHF becomes the ICU4J value, and `id` IDR the behaviour's value.
- **`main` moved.** For this run, `executors/rust/main` moved from `cb3017dc17` to `b7d4019264` in a change of its own, because cash rounding is newer than the old commit. The two earlier reports were run at the old one. At the new one, `main` matches 24,536 of the 27,138 rows of `currency_fmt` (2.4.0: 24,388), and 7,059 of the 7,140 rows of `cldr_decimal_fmt` that it can run (2.4.0: 6,898).
- **What the bulk currency data does not reach.** Four of the causes above show in no row of `currency_fmt`. It has no `cf` keyword and no EEK row. Its `ml`, `mr`, `or` and `ta` rows have only the amounts 1.2 and -1230.05, which are too small to show the grouping. Its 20 rows with a symbol that ends with a combining mark (`ne` NPR) match. It has no cash, precision or plus sign input either.
- **What the behaviours do not reach.** The largest cause in the bulk data is compact rounding of small amounts: 0.0083 USD, or 1.2 in a currency without fraction digits ([currency_fmt_icu4x.md](currency_fmt_icu4x.md)). No behaviour test has such an amount.

## What this change adds

- Data and generator: [testgen/icu79/currency/behaviours](../testgen/icu79/currency/behaviours), [currency_fmt_behaviours.py](../testgen/generators/currency_fmt_behaviours.py)
- ICU4X executor code: [currencyfmt.rs](../executors/rust/src/currencyfmt.rs) runs both currency test types. It takes cash rounding and the sign display, and reports the precision options as unsupported.
- Schemas: [schema/currency_fmt_behaviours](../schema/currency_fmt_behaviours)
- Small edits that register the test type

## Not done

- `currency_fmt_behaviours` is not in `run_config.json`, so CI and `generateDataAndRun.sh` do not run it yet.
- Only the ICU4X executor has it.
- The tests have no ICU number skeleton, only the ECMA-402 style options.
- The data is a draft in a fork. The copy here needs an update when that draft changes.

Checks that were run: the schemas are valid, and the generated data and the test output match them. The 2.4 and `main` executors build, and the 2.2 executor passes `cargo check`. `rustfmt --check` is clean on the changed Rust files, and clippy has no warning in them. The generator stopped on each of 10 malformed copies of the data.

## How to rerun

<details>
<summary>Commands</summary>

```bash
# In testgen/
python3 testdata_gen.py --icu_versions icu79 --test_types currency_fmt_behaviours
# In the repository root
mkdir -p TEMP_DATA/testData/icu79 TEMP_DATA/testOutput TEMP_DATA/testReports
cp testgen/icu79/currency_fmt_behaviours_*.json TEMP_DATA/testData/icu79/
# Build one executor (2.4 or main). Needs Rust 1.88 or later.
cargo build --release --manifest-path executors/rust/main/Cargo.toml --target-dir executors/rust/target
# In testdriver/
python3 testdriver.py --icu_version icu79 --output_name icu79@icu4x_main --exec rust \
  --test_type currency_fmt_behaviours --file_base ../TEMP_DATA --per_execution 100000 --ignore null
# In verifier/. The dashboard is TEMP_DATA/testReports/index.html.
python3 verifier.py --file_base ../TEMP_DATA --exec rust --test_type currency_fmt_behaviours --platform_order ICU4X
```

</details>
