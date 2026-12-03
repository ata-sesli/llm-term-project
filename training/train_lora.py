"""LoRA fine-tuning of Qwen2.5-Coder-7B-Instruct on the TurkishQL training set (NVIDIA GPU, e.g. A100).

Input:  data/train/train.jsonl and val.jsonl from scripts/make_train_set.py ({"messages": [system, user, assistant]}).
Output: <out>/adapter  (LoRA weights, ~160 MB - upload to Hugging Face Hub, never commit to git)
        <out>/merged   (base + LoRA merged in bf16, served with vLLM for the evaluation)
        <out>/train_log.json (loss curve, settings, duration - for the report)

The loss is computed only on the assistant answer (the SQL), not on the long prompt.

    python training/train_lora.py --max-steps 50          # smoke test, ~5 min
    python training/train_lora.py                         # full run (reported: 81 steps, 14.7 min, A100 40 GB)
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import torch
from datasets import load_dataset
from peft import LoraConfig, PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import SFTConfig, SFTTrainer

ROOT = Path(__file__).resolve().parent.parent


def to_prompt_completion(example: dict) -> dict:
    """Conversational prompt-completion format: TRL then trains only on the completion (the SQL)."""
    msgs = example["messages"]
    return {"prompt": msgs[:-1], "completion": msgs[-1:]}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="Qwen/Qwen2.5-Coder-7B-Instruct")
    ap.add_argument("--data", default=str(ROOT / "data" / "train"))
    ap.add_argument("--out", default=str(ROOT / "training" / "out"))
    ap.add_argument("--epochs", type=float, default=1)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--lora-r", type=int, default=16)
    ap.add_argument("--batch-size", type=int, default=2)
    ap.add_argument("--grad-accum", type=int, default=8)
    ap.add_argument("--max-length", type=int, default=2560)
    ap.add_argument("--max-steps", type=int, default=-1, help="> 0 for a quick smoke test")
    args = ap.parse_args()

    out = Path(args.out)
    data = load_dataset("json", data_files={"train": f"{args.data}/train.jsonl", "validation": f"{args.data}/val.jsonl"})
    data = data.map(to_prompt_completion, remove_columns=["messages"])

    tokenizer = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=torch.bfloat16,
                                                 attn_implementation="sdpa")

    config = SFTConfig(
        output_dir=str(out / "checkpoints"),
        num_train_epochs=args.epochs,
        max_steps=args.max_steps,
        per_device_train_batch_size=args.batch_size,
        per_device_eval_batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accum,
        gradient_checkpointing=True,
        learning_rate=args.lr,
        lr_scheduler_type="cosine",
        warmup_ratio=0.05,
        bf16=True,
        max_length=args.max_length,
        completion_only_loss=True,
        logging_steps=10,
        eval_strategy="steps",
        eval_steps=50,
        save_strategy="no",
        report_to="none",
        seed=42,
    )
    lora = LoraConfig(r=args.lora_r, lora_alpha=2 * args.lora_r, lora_dropout=0.05, task_type="CAUSAL_LM",
                      target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"])
    trainer = SFTTrainer(model=model, args=config, train_dataset=data["train"], eval_dataset=data["validation"],
                         processing_class=tokenizer, peft_config=lora)

    t0 = time.time()
    trainer.train()
    minutes = (time.time() - t0) / 60
    final_eval = trainer.evaluate()

    adapter_dir = out / "adapter"
    trainer.save_model(str(adapter_dir))
    tokenizer.save_pretrained(str(adapter_dir))
    (out / "train_log.json").write_text(json.dumps({
        "base_model": args.model, "args": vars(args), "train_minutes": round(minutes, 1),
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "cpu",
        "train_examples": len(data["train"]), "val_examples": len(data["validation"]),
        "final_eval": final_eval, "log_history": trainer.state.log_history,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"training took {minutes:.1f} min, eval loss {final_eval.get('eval_loss')}")

    if args.max_steps > 0:
        print("smoke test finished - not merging")
        return
    # merge LoRA into the base weights so vLLM / llama.cpp can load a plain model
    del trainer, model
    torch.cuda.empty_cache()
    base = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=torch.bfloat16)
    merged = PeftModel.from_pretrained(base, str(adapter_dir)).merge_and_unload()
    merged.save_pretrained(str(out / "merged"), safe_serialization=True)
    tokenizer.save_pretrained(str(out / "merged"))
    print(f"merged model -> {out / 'merged'}")


if __name__ == "__main__":
    main()
