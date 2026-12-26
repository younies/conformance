# CLDR currency behaviours (draft)

A copy of `common/testData/currency/behaviours/behaviours.tsv` from the draft
pull request https://github.com/younies/cldr/pull/27, at commit
`b43d477188092ed05ad6d6c5c9d681b3bcf20ea3`. The pull request is in a fork, and
the file is not in the CLDR repository yet.

Each line is one test input of one behaviour of UTS #35 currency formatting.
`expected` is the value that ICU4J 79.1 gives, and `status` says how that value
stands against the behaviour. Only a line with the status `ok` is a test.

`testgen/generators/currency_fmt_behaviours.py` turns the file into the
`currency_fmt_behaviours` tests.
