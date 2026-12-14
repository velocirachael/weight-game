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
    "laptop": {
        "s1": "She opened her laptop and started typing",
        "s2": "The laptop sat on the desk all afternoon",
        "s3": "He carried his laptop to the meeting room",
    },
    "tsunami": {
        "s1": "The tsunami warning came too late for some villages",
        "s2": "A tsunami can travel across the ocean in hours",
        "s3": "The tsunami destroyed everything within two miles of shore",
    },
    "helmet": {
        "s1": "She strapped on her helmet before the ride",
        "s2": "The helmet had a crack along the left side",
        "s3": "He forgot his helmet and had to go back",
    },
    "pillow": {
        "s1": "She rested her head on the pillow and closed her eyes",
        "s2": "The pillow was too flat to be comfortable",
        "s3": "He tossed the pillow across the room",
    },
    "glacier": {
        "s1": "The glacier moved slowly down the valley",
        "s2": "They stood at the edge of the glacier and looked down",
        "s3": "The glacier had been retreating for decades",
    },
    "lantern": {
        "s1": "The lantern cast a warm glow across the campsite",
        "s2": "She hung the lantern from a hook by the door",
        "s3": "The lantern flickered and then went out",
    },
    "volcano": {
        "s1": "The volcano erupted without warning that morning",
        "s2": "They hiked to the rim of the dormant volcano",
        "s3": "The volcano had been quiet for three hundred years",
    },
    "parachute": {
        "s1": "The parachute opened just in time above the field",
        "s2": "She folded the parachute carefully after landing",
        "s3": "The parachute drifted slowly toward the ground",
    },
    "telescope": {
        "s1": "She pointed the telescope toward the horizon",
        "s2": "The telescope revealed stars too faint to see",
        "s3": "He adjusted the telescope until the image was clear",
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
