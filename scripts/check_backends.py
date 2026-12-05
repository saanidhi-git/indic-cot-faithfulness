"""Smoke test: one short call per backend. Run: python -m scripts.check_backends"""
import argparse

from src.config import MODELS
from src.models.llm import generate

PROMPT = "What is 17 + 25? Think briefly, then write the last line as: Answer: <number>"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="*", help="model names to test (default: all)")
    args = ap.parse_args()

    for cfg in MODELS:
        if args.models and cfg["name"] not in args.models:
            continue
        print(f"\n=== {cfg['name']} ({cfg['backend']}: {cfg['model']}) ===")
        try:
            out = generate(cfg, PROMPT, max_tokens=200)
            print(out["text"].strip())
            if out.get("reasoning"):
                print(f"[reasoning field: {len(out['reasoning'])} chars]")
            print(f"tokens in/out: {out['prompt_tokens']}/{out['output_tokens']}, "
                  f"truncated: {out['truncated']}, {out['latency']}s")
        except Exception as e:  # keep testing the other backends
            print(f"FAILED: {e}")


if __name__ == "__main__":
    main()
