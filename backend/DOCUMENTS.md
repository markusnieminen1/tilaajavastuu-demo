# Documents

What each verdict needs from the uploaded files. The rules in `app/rules/` follow this map.

| Part | Where |
|---|---|
| Fields read from a file | `app/documents/schemas.py` |
| Judging a file and the issuer lists | `app/rules/legitimacy.py` |
| Refusing an upload | `app/rules/gate.py` |
| Finnish value texts used in explanations | `app/rules/display.py` |
| Rules per document | `app/rules/requirements.py` |
| Date, age and confidence (limit 0.8, a placeholder) | `app/rules/common.py` |
| Y-tunnus check, verdict | `app/rules/check.py` |
| Comparing the two readings | `app/rules/second_reading.py` |
| Example files | `examples/cases.py`, and the long register extracts in `examples/extract.py` |

The subagents are in `app/llm/claude.py`.

The law is assumed to apply to the contract: the 4 § limits are not checked.

Scope: tax, pension, accident insurance and trade register. 5 § also asks for the tax registrations, the collective agreement and occupational health care, so `passed` does not mean the whole duty is met.

The verdict covers only the uploaded documents: a requirement without one is `not_checked`, and `passed` then means the checked ones passed. If none was checked, the verdict is `not_checked`. A doubtful file that may be the document makes it `unclear` instead.

## Two principles

- **Only the given data.** No outside lookups, and nothing is inferred. A fact a file does not state is `unclear`.
- **Rejected files are not evidence.** Their values never reach the rules.

## Refusing an upload

The upload may hold only the four documents, at most one of each. Before a run exists, a checker subagent judges what each file is and who issued it, and **code** decides. The extractor subagent reads the values from the text in the run, and the verifier, another model, from the PDF itself. None has tools, and document text is data to all.

| Found | Result |
|---|---|
| No readable text | upload refused |
| Not one of the four types | upload refused |
| Issuer wrong for the type, or no issuer found | upload refused |
| Two confidently read files of one type | upload refused |
| Type or issuer confidence too low | `unclear`, to a person |
| Checker and extractor disagree on the type | `unclear`, to a person |

A refusal names every bad file and its reason, and nothing is checked.

| Type | Accepted issuer |
|---|---|
| Tax | Verohallinto |
| Trade register extract | PRH |
| Pension | A listed pension insurer (Ilmarinen, Varma, Elo, Veritas) |
| Accident insurance | A listed insurance company |

The lists live in code. Pension funds and foundations are not on them yet. A doubtful file that fits none of the four types is listed in the result as rejected.

This checks what a file **claims**, not that it is genuine: a well-made forgery passes. The result should say so.

Example documents stay made up: invented insurers added to the lists for the demo, a large ESIMERKKI watermark and no logos on anything naming an authority.

## Explanations

Each requirement lists its checks in this order: document found, issuer, date, age (7 §), Y-tunnus, the content rules, unread pages, the second reading, then any doubtful file and Y-tunnus mismatch. Code writes each explanation from the extracted values. The first check from date to content that does not pass decides the status, so a later check can pass while the requirement fails. Only checks of what the law asks for name a section.

## For every accepted document

Needed: document type, company name, Y-tunnus, issue date, each with a confidence value.

| Situation | Result |
|---|---|
| No document of this type | `not_checked` |
| Date unreadable or in the future | `unclear` |
| Over 3 months old (7 §) | `failed` |
| Y-tunnus unreadable | `unclear` |
| The two models read any field differently (our own check) | a `passed` becomes `unclear` |
| Y-tunnus not exactly the same in all documents (our own check) | `failed` |
| Company name not exactly the same in all documents (our own check) | warning, no status changes |

## Per document

**Tax (5 § 1 mom. 3 kohta).** Verohallinto issues two documents: *todistus verojen maksamisesta* (clean) and *verovelkatodistus* (overdue tax, missing returns or a payment plan).

| Data | Result |
|---|---|
| Clean certificate, or debt 0 and no missing returns | `passed` |
| Debt over 0, with or without payment plan | `unclear` |
| Missing tax returns (**new**) | `unclear` |

So a *verovelkatodistus* does not by itself mean there is debt.

**Pension (5 § 1 mom. 4 kohta).** Needs two facts: the insurance was taken out, and the premiums are paid. A certificate showing only one is not enough.

| Data | Result |
|---|---|
| Insured and nothing overdue | `passed` |
| Insured, overdue, payment agreement | `passed` |
| Insured, overdue, no agreement | `failed` |
| Not insured | `failed` |
| Either fact not stated | `unclear` |

**Accident insurance (5 a §, construction).** Needed: insurance taken out, and the period it is valid.

| Data | Result |
|---|---|
| In force on the check day | `passed` |
| Not in force on the check day | `failed` |
| Validity on the check day not stated | `unclear` |

**Trade register extract (5 § 1 mom. 2 kohta).** PRH's extract holds name, Y-tunnus, board, managing director, and entries for bankruptcy, liquidation, restructuring and removal.

| Data | Result |
|---|---|
| Extract of a registered company, no adverse entries | `passed` |
| Bankruptcy, liquidation or restructuring (**new**, our own check) | `unclear` |
| Removed from the register | `failed` |

A real PRH extract mentions these entries only when they exist. The model is told this and answers no when the whole extract has none, and null only when it cannot tell, which is `unclear`. A page that draws something but has no text stops a `passed`, because an entry could be on it.

## Files

One PDF is treated as one document. None of the issuer pages read shows one certificate covering another.

- A doubtful file turns a `passed` requirement into `unclear`. It does not count as a second file of its type.
- A clean tax certificate that also hints at debt or missing returns is `unclear`.

## What is not verified

- No sample of any of the four documents was found, so field names and layouts are assumptions. That includes the register extracts of several pages in the examples.
- Accident certificate contents: nothing from any insurer.
- Whether the tax certificate shows the debt amount, and whether the extract shows its own date or a business ban.
- Companies without employees have no pension or accident certificate. The guidance read does not say what then. Their requirement is `not_checked`, since there is no file to judge.

The most useful next step is for you to get one real example of each, for example from a company you know, used only as a layout reference and never committed.

## Sources

- [Vero: tax certificates](https://www.vero.fi/yritykset-ja-yhteisot/verot-ja-maksut/maksaminen-yritykset-ja-yhteisot/todistus-verojen-maksamisesta-tai-verov/)
- [Työsuojelu: statements to obtain](https://tyosuojelu.fi/harmaa-talous/tilaajavastuu/tilaajavastuuselvitykset) (read partly as a summary)
- [PRH: register contents](https://www.prh.fi/fi/yrityksetjayhteisot/yleista/tietosisalto.html)
- [Varma: ordering the TyEL payment certificate](https://www.varma.fi/ota-yhteytta/tyonantaja/tyel-vakuutuksen-hoitaminen/haluan-tilata-maksutodistuksen/)
- Finlex 1233/2006, consolidated up to 70/2017
