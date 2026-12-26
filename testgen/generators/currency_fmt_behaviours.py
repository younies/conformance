# -*- coding: utf-8 -*-
"""Generates currency formatting tests from the CLDR currency behaviours.

The source is behaviours.tsv, a draft file for CLDR's
common/testData/currency/behaviours. A copy is expected in
<icu_version>/currency/behaviours. Each data line is one test input of one
behaviour of UTS #35 currency formatting:

  behaviour ID, one value per Input Set, expected, ai_comment, status

The expected value is the one that ICU4J gives. Only a line with the status
"ok" becomes a test. For the other lines, ICU4J has no value, or its value does
not follow the behaviour.

Each Input Set becomes the setting that the CLDR tool used for the expected
value. It is written as an ECMA-402 option where ECMA-402 has one:

  locale              the locale, as a BCP 47 tag
  locale_keyword_cf   the -u-cf- keyword of the locale
  locale_keyword_nu   the -u-nu- keyword of the locale
  currency            currency
  currency_display    currencyDisplay (noCurrency is not an ECMA-402 value)
  format_length       short: notation compact and compactDisplay short
  currency_usage      cash: currencyUsage cash (not an ECMA-402 option)
  precision           minimum and maximum FractionDigits or SignificantDigits
  explicit_plus       yes: signDisplay always
  number              the input

An empty value means that the behaviour does not use the Input Set. ICU4J
rounds half-even by default, so every test has roundingMode "halfEven".
"""
import logging
import os
import re

from generators.base import DataGenerator

# The CLDR file, under the ICU version directory.
SOURCE_FILE = os.path.join("currency", "behaviours", "behaviours.tsv")

TEST_TYPE = "currency_fmt_behaviours"
TEST_FILE = "currency_fmt_behaviours_test.json"
VERIFY_FILE = "currency_fmt_behaviours_verify.json"

# The first column, and the columns after the Input Sets.
BEHAVIOUR_COLUMN = "# behaviour_id"
RESULT_COLUMNS = ["expected", "ai_comment", "status"]

# The only status whose expected value is one for a test.
STATUS_OK = "ok"

# Input Set -> value -> ECMA-402 style options.
OPTIONS = {
    "currency_display": {
        "symbol": {"currencyDisplay": "symbol"},
        "symbolNarrow": {"currencyDisplay": "narrowSymbol"},
        "code": {"currencyDisplay": "code"},
        "name": {"currencyDisplay": "name"},
        # Not an ECMA-402 value. It is UnitWidth.HIDDEN in ICU.
        "noCurrency": {"currencyDisplay": "noCurrency"},
    },
    "format_length": {
        "standard": {},
        "short": {"notation": "compact", "compactDisplay": "short"},
    },
    # Not an ECMA-402 option. It is CurrencyUsage in ICU.
    "currency_usage": {
        "standard": {},
        "cash": {"currencyUsage": "cash"},
    },
    "explicit_plus": {
        "no": {},
        "yes": {"signDisplay": "always"},
    },
    # "yes" has no setting: ICU4J has no API for it, so no line has a value.
    "append_iso": {
        "no": {},
    },
}

# Input Set -> key of the locale keyword, and the values that it can have.
# None stands for any value with the form of a keyword value, such as the ID
# of a numbering system.
LOCALE_KEYWORDS = {
    "locale_keyword_cf": ("cf", {"standard", "account"}),
    "locale_keyword_nu": ("nu", None),
}

# The value of a locale keyword Input Set that stands for "no keyword".
NO_KEYWORD = "none"

# The other Input Sets.
LOCALE = "locale"
CURRENCY = "currency"
NUMBER = "number"
PRECISION = "precision"

INPUT_SETS = (
    set(OPTIONS) | set(LOCALE_KEYWORDS) | {LOCALE, CURRENCY, NUMBER, PRECISION}
)

# "default", or the minimum and maximum number of fraction or significant digits.
PRECISION_DEFAULT = "default"
PRECISION_PATTERN = re.compile(r"(fraction|significant):([0-9]+)-([0-9]+)")
PRECISION_OPTIONS = {
    "fraction": ("minimumFractionDigits", "maximumFractionDigits"),
    "significant": ("minimumSignificantDigits", "maximumSignificantDigits"),
}

KEYWORD_VALUE_PATTERN = re.compile(r"[a-z0-9]{3,8}")


class CurrencyFmtBehavioursGenerator(DataGenerator):
    def process_test_data(self):
        source_file = os.path.join(self.icu_version, SOURCE_FILE)
        if not os.path.exists(source_file):
            # Most ICU versions have no CLDR currency behaviours.
            logging.debug("No currency behaviours in %s", source_file)
            return None

        input_sets, rows, line_count = self.read_tsv(source_file)

        # The label of a test is its line number in the TSV file.
        max_digits = self.computeMaxDigitsForCount(line_count)
        test_list = []
        verify_list = []
        skipped = {}
        for row in rows:
            status = row["status"]
            if status != STATUS_OK:
                skipped[status] = skipped.get(status, 0) + 1
                continue

            where = "%s:%d" % (source_file, row["line"])
            if not row["expected"]:
                raise ValueError("%s: no expected value" % where)
            try:
                locale, number, options = self.settings(row, input_sets)
            except ValueError as error:
                raise ValueError("%s: %s" % (where, error)) from error

            label = str(row["line"]).rjust(max_digits, "0")
            test_list.append(
                {
                    "label": label,
                    "behaviour_id": row[BEHAVIOUR_COLUMN],
                    "locale": locale,
                    "input": number,
                    "options": options,
                }
            )
            verify_list.append({"label": label, "verify": row["expected"]})

        json_test = {
            "Test scenario": TEST_TYPE,
            "test_type": TEST_TYPE,
            "description": "Currency formatter test cases from the CLDR currency behaviours: the test inputs of the behaviours of UTS #35 currency formatting. The option entries follow ECMA-402 where it has a matching option.",
            "source": {
                "repository": "cldr",
                "path": "common/testData/currency/behaviours",
            },
            "url": "https://github.com/younies/cldr/pull/27",
            "tests": self.sample_tests(test_list),
        }
        json_verify = {
            "Test scenario": TEST_TYPE,
            "test_type": TEST_TYPE,
            "verifications": self.sample_tests(verify_list),
        }

        self.saveJsonFile(TEST_FILE, json_test)
        self.saveJsonFile(VERIFY_FILE, json_verify)

        logging.info(
            "Currency Format Behaviours Test (%s): %d tests created, lines without an expected value: %s",
            self.icu_version,
            len(test_list),
            skipped,
        )
        return None

    def read_tsv(self, path):
        # Returns the names of the Input Sets, one dictionary per data line,
        # and the number of lines. The expected value can start or end with a
        # space or a no-break space, so nothing is stripped.
        with open(path, encoding="utf-8") as tsv_file:
            lines = tsv_file.read().split("\n")

        columns = lines[0].split("\t")
        input_sets = columns[1 : -len(RESULT_COLUMNS)]
        if (
            columns[0] != BEHAVIOUR_COLUMN
            or columns[-len(RESULT_COLUMNS) :] != RESULT_COLUMNS
        ):
            raise ValueError(
                "%s: the columns are not %s, the Input Sets, %s"
                % (path, BEHAVIOUR_COLUMN, ", ".join(RESULT_COLUMNS))
            )
        # A new Input Set needs a setting here, so that it cannot pass unnoticed.
        unknown = [name for name in input_sets if name not in INPUT_SETS]
        if unknown:
            raise ValueError(
                "%s: no test setting for the Input Sets %s" % (path, ", ".join(unknown))
            )

        rows = []
        for line_number, line in enumerate(lines[1:], start=2):
            if not line:
                continue
            values = line.split("\t")
            if len(values) != len(columns):
                raise ValueError(
                    "%s:%d: expected %d columns, found %d"
                    % (path, line_number, len(columns), len(values))
                )
            row = dict(zip(columns, values))
            row["line"] = line_number
            rows.append(row)
        return input_sets, rows, len(lines)

    def settings(self, row, input_sets):
        # Returns the locale, the input and the options of one line. Stops at
        # a value that has no setting here.
        for name in (LOCALE, CURRENCY, NUMBER):
            if not row.get(name):
                raise ValueError("no value for the Input Set %s" % name)

        options = {"style": "currency", "currency": row[CURRENCY]}
        keywords = {}
        for name in input_sets:
            value = row[name]
            if not value:
                # The behaviour does not use this Input Set.
                continue

            if name in OPTIONS:
                if value not in OPTIONS[name]:
                    raise ValueError(no_setting(name, value))
                options.update(OPTIONS[name][value])
            elif name in LOCALE_KEYWORDS:
                if value == NO_KEYWORD:
                    continue
                key, known_values = LOCALE_KEYWORDS[name]
                if known_values is None:
                    known = KEYWORD_VALUE_PATTERN.fullmatch(value)
                else:
                    known = value in known_values
                if not known:
                    raise ValueError(no_setting(name, value))
                keywords[key] = value
            elif name == PRECISION:
                options.update(precision_options(value))

        if "currencyUsage" in options and row.get(PRECISION, "") not in (
            "",
            PRECISION_DEFAULT,
        ):
            raise ValueError("currency_usage and precision both set a precision")

        locale = row[LOCALE].replace("_", "-")
        if keywords:
            # BCP 47 has the keywords in the order of their keys.
            locale += "-u" + "".join(
                "-%s-%s" % (key, keywords[key]) for key in sorted(keywords)
            )

        options["roundingMode"] = "halfEven"
        return locale, row[NUMBER], options


def precision_options(value):
    # "fraction:0-2" and "significant:1-3" give the two ECMA-402 options.
    if value == PRECISION_DEFAULT:
        return {}
    match = PRECISION_PATTERN.fullmatch(value)
    if not match:
        raise ValueError(no_setting(PRECISION, value))
    minimum_option, maximum_option = PRECISION_OPTIONS[match.group(1)]
    return {
        minimum_option: int(match.group(2)),
        maximum_option: int(match.group(3)),
    }


def no_setting(name, value):
    return "no test setting for the value %s of the Input Set %s" % (value, name)
