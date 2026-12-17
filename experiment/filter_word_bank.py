"""
Filter Universal Word Bank for a specific model's tokenizer.

Layer 2: Takes the universal bank (tokenizer-agnostic) and produces
a model-specific view by keeping only words that tokenize as a
single token in the target model.

Usage:
  python filter_word_bank.py                    # default: gpt2
  python filter_word_bank.py gpt2
  python filter_word_bank.py meta-llama/Llama-3-8B
  python filter_word_bank.py Qwen/Qwen2-7B

Runs in seconds. No heavy computation.

Requirements: transformers
"""

import json
import os
import sys
from transformers import AutoTokenizer


def filter_for_model(universal_path, model_name="gpt2"):
    print(f"Loading universal word bank from {universal_path}...")
    with open(universal_path, 'r') as f:
        bank = json.load(f)

    print(f"  {bank['total_candidates']} universal candidates.")
    print(f"Loading tokenizer for {model_name}...")
    tokenizer = AutoTokenizer.from_pretrained(model_name)

    filtered = []
    skipped = 0

    for candidate in bank['words']:
        word = candidate['word']
        tokens = tokenizer.encode(' ' + word)
        if len(tokens) == 1:
            filtered.append(candidate)
        else:
            skipped += 1

    # Build output
    safe_model_name = model_name.replace('/', '_')
    output_path = os.path.join(
        os.path.dirname(universal_path),
        f"word_bank_{safe_model_name}.json"
    )

    output = {
        "metadata": {
            "source": bank['metadata']['source'],
            "total_semcor_sentences": bank['metadata']['total_semcor_sentences'],
            "sentences_scanned": bank['metadata']['sentences_scanned'],
            "tokenizer": model_name,
            "filter": f"Single-token in {model_name} + 2+ senses + 3+ sentences each",
            "universal_bank": universal_path,
        },
        "total_candidates": len(filtered),
        "skipped_multi_token": skipped,
        "words": filtered,
    }

    with open(output_path, 'w') as f:
        json.dump(output, f, indent=2)

    print(f"\nFiltered word bank saved to {output_path}")
    print(f"  {len(filtered)} single-token words (skipped {skipped} multi-token)")

    homonyms = sum(1 for c in filtered if c["sense_type"] == "homonym")
    polysemes = sum(1 for c in filtered if c["sense_type"] == "polyseme")
    print(f"  Homonyms: {homonyms}")
    print(f"  Polysemes: {polysemes}")

    print(f"\nTop 20:")
    for c in filtered[:20]:
        senses_preview = ', '.join(
            f"{sk.split('.')[0]}.{sk.split('.')[1]}({v['n_sentences']})"
            for sk, v in list(c["senses"].items())[:3]
        )
        print(f"  {c['word']:15s}  type={c['sense_type']:10s}  "
              f"senses={c['n_attested_senses']:2d}  sents={c['total_sentences']:4d}  "
              f"[{senses_preview}]")

    return filtered


if __name__ == "__main__":
    model = sys.argv[1] if len(sys.argv) > 1 else "gpt2"
    universal = os.path.join(os.path.dirname(__file__), "word_bank_universal.json")

    if not os.path.exists(universal):
        print(f"Error: {universal} not found.")
        print("Run build_word_bank_universal.py first.")
        sys.exit(1)

    filter_for_model(universal, model)
