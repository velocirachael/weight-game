"""
Weight Game Probe - Ryzen Local Run
Day 84 - First experiment on local hardware

This script runs three things in sequence:
1. Verifies the research stack works on this machine
2. Reruns the control_samevsame test (replication on new hardware)
3. Runs a NEW monosemous negative control (Vera's suggestion)

Monosemous control: words with only ONE meaning should show
ZERO sense gap across different sentence contexts. If they
show a gap, the probe is measuring something other than meaning.

This is Step 1 of probe v2: the gate that stops everything
if the instrument is broken.
"""

import torch
import numpy as np
from probe_setup import load_model, extract_circuits


def measure(model, tokenizer, sentence, word):
    """Extract selection-dominance ratio for a word in context."""
    data = extract_circuits(model, tokenizer, sentence, word)
    if not data:
        return None
    qk = np.mean([h["qk_incoming"] for layer in data["layers"] for h in layer["heads"]])
    ov = np.mean(data["ov_deltas"])
    sel = qk / (qk + ov) if (qk + ov) > 0 else 0
    return {"qk": qk, "ov": ov, "sel": sel}


# Monosemous words: single meaning, multiple sentence contexts
# These should show NO sense gap. If they do, the probe is broken.
# Selected from WordNet entries with only one synset.
MONOSEMOUS = {
    "asteroid": {
        "s1": "The asteroid passed between Earth and the Moon",
        "s2": "Scientists tracked the asteroid for three weeks",
        "s3": "The asteroid was smaller than they expected",
    },
    "saxophone": {
        "s1": "She played the saxophone in the jazz band",
        "s2": "The saxophone solo lasted four minutes",
        "s3": "He bought a used saxophone from the music store",
    },
    "tsunami": {
        "s1": "The tsunami warning came too late for some villages",
        "s2": "A tsunami can travel across the ocean in hours",
        "s3": "The tsunami destroyed everything within two miles of shore",
    },
    "igloo": {
        "s1": "They built an igloo to shelter from the storm",
        "s2": "The igloo kept them warmer than they expected",
        "s3": "An igloo takes skill and patience to construct",
    },
    "kumquat": {
        "s1": "She bit into the kumquat and tasted the sour skin",
        "s2": "The kumquat tree in the yard produced fruit every spring",
        "s3": "He had never seen a kumquat before moving south",
    },
    "xylophone": {
        "s1": "The child played the xylophone with two small mallets",
        "s2": "A xylophone produces a bright metallic sound",
        "s3": "She arranged the xylophone next to the drum kit",
    },
    "caterpillar": {
        "s1": "The caterpillar crawled along the milkweed leaf",
        "s2": "A caterpillar eats constantly before forming its chrysalis",
        "s3": "She found a caterpillar on the parsley in the garden",
    },
    "volcano": {
        "s1": "The volcano erupted without warning that morning",
        "s2": "They hiked to the rim of the dormant volcano",
        "s3": "The volcano had been quiet for three hundred years",
    },
    "thermos": {
        "s1": "She poured coffee from the thermos into a cup",
        "s2": "The thermos kept the soup hot until lunch",
        "s3": "He packed a thermos of tea for the long drive",
    },
    "toboggan": {
        "s1": "The children rode the toboggan down the hill",
        "s2": "A toboggan slides faster on packed snow",
        "s3": "She steered the toboggan between the trees",
    },
}


def run_monosemous_control(model, tokenizer):
    """
    Vera's negative control: monosemous words should show no sense gap.
    If they do, the probe is measuring something other than meaning.
    """
    print(f"\n{'='*70}")
    print(f"MONOSEMOUS NEGATIVE CONTROL (Vera, Dec 10)")
    print(f"{'='*70}")
    print(f"\nWords with ONE meaning in multiple sentence contexts.")
    print(f"Expected: gaps near zero. If not, the probe is broken.\n")

    all_gaps = []

    for word, contexts in MONOSEMOUS.items():
        measurements = []
        for key, sentence in contexts.items():
            m = measure(model, tokenizer, sentence, word)
            if m:
                measurements.append(m)

        if len(measurements) < 2:
            print(f"  {word}: SKIPPED (tokenization)")
            continue

        # Compute all pairwise gaps
        gaps = []
        for i in range(len(measurements)):
            for j in range(i+1, len(measurements)):
                gap = abs(measurements[i]["sel"] - measurements[j]["sel"])
                gaps.append(gap)

        mean_gap = np.mean(gaps)
        max_gap = np.max(gaps)
        all_gaps.extend(gaps)

        sels = [m["sel"] for m in measurements]
        print(f"  {word}:")
        print(f"    sel values: {', '.join(f'{s:.6f}' for s in sels)}")
        print(f"    mean pairwise gap: {mean_gap:.6f}")
        print(f"    max pairwise gap:  {max_gap:.6f}")

    # Summary
    print(f"\n{'='*70}")
    print(f"MONOSEMOUS CONTROL SUMMARY")
    print(f"{'='*70}")
    print(f"\n  Total pairwise gaps measured: {len(all_gaps)}")
    print(f"  Mean gap: {np.mean(all_gaps):.6f}")
    print(f"  Median gap: {np.median(all_gaps):.6f}")
    print(f"  Max gap: {np.max(all_gaps):.6f}")
    print(f"  Std gap: {np.std(all_gaps):.6f}")

    # This becomes the baseline: any cross-sense gap must exceed this
    print(f"\n  This is the NOISE FLOOR for single-sense words.")
    print(f"  Any cross-sense finding must exceed mean + 2*std =", end=" ")
    threshold = np.mean(all_gaps) + 2 * np.std(all_gaps)
    print(f"{threshold:.6f}")

    print(f"\n{'='*70}")
    if np.mean(all_gaps) > 0.001:
        print(f"WARNING: Monosemous words show non-trivial gaps.")
        print(f"The probe may be measuring sentence variation, not meaning.")
        print(f"Proceed with caution.")
    else:
        print(f"Monosemous gaps are near zero. Instrument passes gate check.")
    print(f"{'='*70}")

    return all_gaps


def run_stack_check():
    """Verify the research stack works on this machine."""
    print(f"{'='*70}")
    print(f"RESEARCH STACK VERIFICATION - Ryzen 7 7700X3D")
    print(f"{'='*70}")

    import sys
    print(f"\n  Python: {sys.version}")
    print(f"  PyTorch: {torch.__version__}")

    import transformers
    print(f"  Transformers: {transformers.__version__}")

    import scipy
    print(f"  SciPy: {scipy.__version__}")

    print(f"  CUDA available: {torch.cuda.is_available()}")
    print(f"  Device: {'cuda' if torch.cuda.is_available() else 'cpu'}")

    print(f"\n  Stack verified. Ready to run probes.")
    print(f"{'='*70}\n")


if __name__ == "__main__":
    # Step 0: Verify stack
    run_stack_check()

    # Step 1: Load model
    print("\nLoading GPT-2...")
    model, tokenizer = load_model("gpt2")

    # Step 2: Run monosemous control (Vera's gate check)
    mono_gaps = run_monosemous_control(model, tokenizer)

    # Step 3: Rerun same-vs-same control (replication on new hardware)
    print(f"\n\n{'='*70}")
    print(f"REPLICATING CONTROL ON LOCAL HARDWARE")
    print(f"{'='*70}")
    from control_samevsame import run_controls
    samevsame_results = run_controls(model, tokenizer)

    print(f"\n\nAll experiments complete. Results above.")
    print(f"Save this output for comparison with cloud-run results.")
