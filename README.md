# Sandrart Historical RAG

Research companion to *From Historical Indexing to Retrieval-Augmented Generation: Evaluating the Knowledge Organization of Sandrart’s Iconologia Deorum (1680)*, by Sascha Frank.

Four corpus variants (fixed, structural, historical precise, historical extended) are compared using 50 questions, BM25 retrieval and ten model configurations. The main and exploratory transfer experiments comprise 2,000 answers. This repository provides reconstruction and evaluation software, text-minimized benchmark data and numerical results. Full experimental reproduction requires the original source revision, model versions and access to the judge API. Aggregate results are in `results/`.

## Setup

Python 3.11 was used for retrieval. Reconstruction and evaluation scripts use the standard library, plus the external Tutor retriever. Install analysis dependencies in a virtual environment using `pip install -r requirements.txt`. From the repository root:

```bash
git clone https://github.com/IMTEK-Simulation/RAG-Course-Tutor-Single-Teacher.git ../RAG-Course-Tutor-Single-Teacher
git -C ../RAG-Course-Tutor-Single-Teacher checkout cda9ece082307c212ec7a3ed3ca4031bd2a47655
TUTOR=$(realpath ../RAG-Course-Tutor-Single-Teacher)
mkdir -p data output
```

Obtain the original DTA TEI file (see DATA_LICENSE.md) and save it as `data/sandrart_iconologia_1680.TEI-P5.xml`. Use the same source revision as the study; the expected SHA-256 of generated `output/source.json` is `030a698a8b8a194bc0b0cdd3e8df75695971f5911af9e319ed9612f7b2baef12`.

## Reconstruction and corpora

```bash
R=scripts/reconstruction
C=scripts/corpus
XML=data/sandrart_iconologia_1680.TEI-P5.xml
python3 "$R/01_extract_register.py" "$XML" --output output
python3 "$R/02_extract_source.py" "$XML" --output output
for s in 03_build_documents 03b_refine_documents 04_analyze_coverage 05a_extract_plate_descriptions 05c_recover_references; do
  python3 "$R/$s.py" --output output || exit 1
done
python3 "$R/05c_apply_recovery.py" --output output --validation validation/recovery_validation_091.json
python3 "$R/05d_resolve_indirect.py" --output output
python3 "$R/05d_apply_indirect.py" --output output --validation validation/indirect_validation_038.json
for s in 05e_analyze_remaining 05f_extract_marginalia 05g_finalize_historical; do
  python3 "$R/$s.py" --output output || exit 1
done
for s in 06a_build_fixed_chunks 06b_build_structural_chunks 06c_build_historical_corpus; do
  python3 "$C/$s.py" --output output || exit 1
done
python3 "$C/06d_export_tutor_courses.py" --output output --courses-dir "$TUTOR/data/courses"
```

Export requires fresh course directories. Export defaults preserve the original course metadata; the university endpoint is not required for offline retrieval. Expected chunk counts: A 703, B 684, C1 1085, C2 1100.

## Evaluation

Restore the original benchmark locally after source reconstruction using:

```bash
python3 scripts/analysis/09_restore_benchmark.py
```

Run from the repository root:

```bash
E=scripts/evaluation
python3 "$E/07a_evaluate_retrieval.py" --tutor "$TUTOR" --output output
python3 "$E/07b_evaluate_answers.py" --dry-run
python3 "$E/07b_evaluate_answers.py"
python3 "$E/07d_evaluate_gemma12b.py"
bash "$E/07e_run_gemma_suite.sh"
python3 "$E/07f_evaluate_transfer.py" --model qwen3.5:4b --results evaluation_answers_qwen35
python3 "$E/07f_evaluate_transfer.py" --model gemma4:e4b --results evaluation_answers_gemma4
```

Ollama must be running on port 11435 (Python scripts accept `--url`). Main runs used Ollama 0.17.7; transfer runs used 0.40.21. Scripts check original model digest prefixes. The fine-tuned Gemma 12B artifact is not supplied; exact regeneration is therefore conditional on access to it. Do not silently substitute weights. The suite wrapper retains the original port and model selection; only its path handling has changed.

Judge calls are paid API requests and transmit retrieved passages. Check rights and API access first. Set `OPENAI_API_KEY` securely in the environment. The original judge identifier is `gpt-6.2-sol`; availability and pricing may differ. Use `--dry-run` first, and specify a budget for each run. Run `07c_evaluate_with_judge.py` once per answer directory, with corresponding judge directory via `--answers` and `--results`.

## Analysis

The original analysis scripts resolve inputs relative to their own location. Copy the three `08*.py` scripts into a separate local analysis workspace together with the original archives: `answer_evaluation.tar.gz`, `gemma12b_evaluation.tar.gz`, `gemma_suite_evaluation.tar.gz`, `transfer_evaluation.tar.gz`, their four `judge_` counterparts and `retrieval_evaluation.tar.gz`. Run `python3 08c_statistics.py` there (it invokes consolidation). Human agreement additionally requires the original completed workbook `08b_menschliche_validierung_sf.xlsx` and `08b_mapping_PRIVATE.csv`; these are not included pending review. Run `python3 08b_evaluate_validation.py` with these inputs. The published aggregate tables can be inspected without API access.

## Rights and citation

See DATA_LICENSE.md and CITATION.cff. The original Tutor is a separate MIT-licensed dependency, not a fork. The accompanying research note will be published separately on SSRN. Its bibliographic reference will be added here once available.

## Fine-tuned model availability

The fine-tuned Gemma 3 12B model used in this study
is publicly available at:

https://huggingface.co/sascha-frank-ai-research/tsft-rag-gemma-3-12b-it

The experiments used a local F16 GGUF conversion
of the published model.

Associated research paper:

Frank, S., & Singh, R. (2026).
Task-Specific Full Fine-Tuning for Retrieval-Augmented
Generation: A Controlled Cross-Family Empirical Study
of Open-Weight Large Language Models.
SSRN. https://doi.org/10.2139/ssrn.7312838
