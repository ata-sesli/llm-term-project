# Fine-tuning TurkishQL's model (LoRA)

Goal: train `Qwen2.5-Coder-7B-Instruct` on Turkish question → SQL pairs for our database and compare it with
the untrained model on the same 60-question test set (report section 3, "Alternative Methods").

Hardware: one NVIDIA GPU with ≥ 24 GB (A100 40/80 GB recommended), Linux or Windows + WSL2.
A Mac (MLX) or a laptop without a large GPU is not used for training.

## 1. Setup (~15–30 min, mostly the ~15 GB model download)

```bash
git clone https://github.com/ata-sesli/llm-term-project && cd llm-term-project
python -m venv .venv-train && source .venv-train/bin/activate
pip install torch==2.7.1 --index-url https://download.pytorch.org/whl/cu126
pip install -r training/requirements-train.txt -r requirements.txt
```

## 2. Training data (~10 s)

```bash
python scripts/make_train_set.py        # -> data/train/{train,val,pairs}.jsonl + report.md
```

The generator drops pairs that leak from the test set (similar question or same SQL shape) and pairs whose SQL needs
a table the prompt does not show. Read `data/train/report.md` before training.

## 3. Smoke test (~10 min)

```bash
python training/train_lora.py --max-steps 50
```

Check that the loss goes down and note the speed (seconds per step) to estimate the full run.

## 4. Full training (~15 min on an A100 40 GB)

```bash
python training/train_lora.py
```

Defaults are the reported run: LoRA r=16 on all attention/MLP projections, lr 1e-4, 1 epoch (81 steps), batch 2 ×
grad-accum 8 (effective 16), bf16, loss only on the SQL answer. Output in `training/out/`: `adapter/` (LoRA),
`merged/` (full model), `train_log.json` (loss curve, duration, GPU - use these numbers in the report).

Reported run (2026-12-02, Colab A100 40 GB): 14.7 min, validation loss 0.0065 (step 50) → 0.0053.

## 5. Evaluation (~10 min)

Install vLLM only after training (it replaces PyTorch). One vLLM server serves the base model and the LoRA adapter,
so both are measured on the same stack (bf16):

```bash
pip install vllm
vllm serve Qwen/Qwen2.5-Coder-7B-Instruct --served-model-name base --port 8000 --max-model-len 4096 \
  --enable-lora --max-lora-rank 16 --lora-modules turkishql-ft=training/out/adapter
```

In another terminal (project venv):

```bash
export LLM_BASE_URL=http://localhost:8000/v1 LLM_API_KEY=none
LLM_MODEL=turkishql-ft python -m turkishql.evaluation.run --methods turkishql,turkishql_no_correction,zero_shot --name ft7b
LLM_MODEL=base python -m turkishql.evaluation.run --methods turkishql,turkishql_no_correction,zero_shot --name base7b
python scripts/compare_runs.py base7b=results/<...>-base7b.json ft7b=results/<...>-ft7b.json \
  --a base7b --b ft7b --out results/finetune_comparison.md
```

On Colab all steps are in `training/colab_train.ipynb`.

## 6. Results and model

- Base vs fine-tuned (TurkishQL method, 60 questions): 66.7 → 68.3 % strict, 78.3 → 83.3 % relaxed; 5 questions
  fixed, 4 broken (frozen code `59b3c56`, A100 80 GB, 2026-12-05), McNemar p = 1.0 (not significant). Write-up: `docs/FINETUNE_RESULTS.md`, full comparison:
  `results/finetune_comparison.md`.
- Adapter: https://huggingface.co/akifkulll/turkishql-qwen2.5-coder-7b-lora (weights are never committed, R8).
- Optional, for a laptop demo: convert `merged/` to GGUF with llama.cpp and load it in Ollama.
