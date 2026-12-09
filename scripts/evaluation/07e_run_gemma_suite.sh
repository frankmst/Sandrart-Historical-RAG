#!/usr/bin/env bash
set -uo pipefail
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)" || exit 1
export SANDRART_SCRIPT_DIR="$SCRIPT_DIR"
export OLLAMA_HOST=127.0.0.1:11435
models=('gemma3:1b' 'gemma3:4b' 'gemma3_12b_finetune.f16.gguf:latest' 'gemma3:27b')
digests=('8648f39daa8f' 'a2af6cc3eb7f' '35bc0d97801f' 'cc88e26d8205')
labels=('gemma1b' 'gemma4b' 'gemma12b_finetune' 'gemma27b')
mkdir -p gemma_suite_logs
for i in "${!models[@]}"; do
    model=${models[$i]}; digest=${digests[$i]}; label=${labels[$i]}
    echo "=== $model ==="
    # Reuse frozen generation code; override only model selection and output path.
    runner=(python3 -u -c 'import runpy,sys,os; ns=runpy.run_path(os.path.join(os.environ["SANDRART_SCRIPT_DIR"],"07d_evaluate_gemma12b.py")); main=ns["main"]; main.__globals__["MODELS"]={sys.argv[1]:sys.argv[2]}; sys.argv=["07d_evaluate_gemma12b.py"]+sys.argv[3:]; main()' "$model" "$digest" --results "evaluation_answers_$label")
    if ! "${runner[@]}" --smoke 2>&1 | tee "gemma_suite_logs/${label}_smoke.log"; then
        echo "Smoke failed: $model"
        ollama stop "$model" || true
        continue
    fi
    if "${runner[@]}" 2>&1 | tee "gemma_suite_logs/${label}.log"; then
        echo "SUCCESS $model"
    else
        echo "FAILED $model"
    fi
    ollama stop "$model" || true
done
paths=(gemma_suite_logs)
for label in "${labels[@]}"; do
    for d in "evaluation_answers_$label" "evaluation_answers_${label}_smoke"; do
        [[ ! -d $d ]] || paths+=("$d")
    done
done
tar -czf gemma_suite_evaluation.tar.gz "${paths[@]}"
