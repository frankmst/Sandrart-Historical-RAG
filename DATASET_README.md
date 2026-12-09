# Text-minimized evaluation data

Source: Joachim von Sandrart, Iconologia Deorum (1680), Deutsches Textarchiv, https://www.deutschestextarchiv.de/book/show/sandrart_iconologia_1680 . See DATA_LICENSE.md. This release does not grant rights to the DTA transcription.

- benchmark/questions_without_quotes.json: 50 questions, modern reference answers and exact source coordinates. Original reference status is retained. Restore quotations locally using `python scripts/analysis/09_restore_benchmark.py` after reconstructing output/source.json. Both source and restored benchmark hashes are checked.
- results/generation_judgments.csv: 2,000 paired generation/judge records, with original model/variant/question identifiers, ratings, token counts, durations and estimated costs. Empty grounding means not applicable. Boolean values are True/False. No prompts, generated answer text, judge rationales, evidence quotations or API response identifiers are included.
- results/retrieval/: original numerical tables and report, plus ranked chunk IDs, scores and source spans without text or headings. 200 searches, 1,000 prefix evaluations.
- validation/human_ratings.csv: 60 ratings and post-blinding mapping. Empty hallucination and refusal fields in the original workbook were coded False as confirmed by the rater; other missing fields and n/a are retained. Free-text notes and the original workbook are withheld.

Run `python scripts/analysis/09_verify_public_results.py` from the repository root to reproduce the central publication table and agreement coefficients without models or API access. The original 08-series scripts still require the original archives; the new verifier does not reproduce every paired statistical test. The benchmark restoration and verifier were tested against the original data. Full answer-level qualitative auditing is not possible with this text-minimized release. Generated answers and reconstruction rationales require separate review before public redistribution.
