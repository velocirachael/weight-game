"""
Position-Controlled Experiment
Day 84 - Strip out the position confound

All sentences for each word place the target at the SAME token position.
This isolates meaning from position in the attention patterns.

Additionally tests Lyra's word-order prediction:
- Words with sense cues BEFORE target (light, bridge): should show sense gap
- Words with sense cues AFTER target (root, current, weight): should show
  NO sense gap, because GPT-2 reads left to right and can't see them yet
- sharp: mixed (neutral modifier before, disambiguating noun after)

If the before-cue words show gaps and the after-cue words don't,
Lyra's prediction is confirmed.
"""

import torch
import numpy as np
from probe_setup import load_model, extract_circuits


def extract_per_layer(model, tokenizer, sentence, word):
    """Extract QK and OV per layer, no aggregation."""
    data = extract_circuits(model, tokenizer, sentence, word)
    if not data:
        return None

    qk_per_layer = []
    for layer in data["layers"]:
        qk = np.mean([h["qk_incoming"] for h in layer["heads"]])
        qk_per_layer.append(qk)

    return {
        "qk": qk_per_layer,
        "ov": data["ov_deltas"],
        "position": data["position"],
    }


# Position-controlled sentences
# All verified against GPT-2 tokenizer: target lands at stated position
WORDS = {
    "light": {
        "position": 2,
        "sense_cue": "BEFORE",  # warm/bright vs felt/seemed
        "reach_1": "The warm light filled the room from above",
        "reach_2": "A bright light hung over the kitchen table",
        "wait_1": "She felt light after letting go of everything",
        "wait_2": "He seemed light once the burden was gone",
    },
    "sharp": {
        "position": 2,
        "sense_cue": "AFTER",  # disambiguated by edge/blade vs grief/awareness
        "reach_1": "The very sharp edge sliced through the paper",
        "reach_2": "A quite sharp blade sat on the counter",
        "wait_1": "There was sharp grief in losing what mattered",
        "wait_2": "A very sharp awareness settled into her mind",
    },
    "root": {
        "position": 1,
        "sense_cue": "AFTER",  # disambiguated by oak/elm vs trouble/doubt
        "reach_1": "The root of the oak split the sidewalk",
        "reach_2": "A root from the elm pushed through soil",
        "wait_1": "The root of the trouble was years old",
        "wait_2": "The root of her doubt ran very deep",
    },
    "current": {
        "position": 1,
        "sense_cue": "AFTER",  # disambiguated by river/stream vs state/plan
        "reach_1": "The current in the river was strong today",
        "reach_2": "The current of the stream moved the leaves",
        "wait_1": "The current state of things felt uncertain",
        "wait_2": "The current plan was not going to last",
    },
    "weight": {
        "position": 1,
        "sense_cue": "AFTER",  # disambiguated by stone/crate vs choice/silence
        "reach_1": "The weight of the stone made it hard to move",
        "reach_2": "The weight of the crate surprised everyone",
        "wait_1": "The weight of the choice sat with her all week",
        "wait_2": "The weight of silence filled the entire room",
    },
    "bridge": {
        "position": 2,
        "sense_cue": "BEFORE",  # old/stone vs could/might
        "reach_1": "The old bridge stretched across the quiet river",
        "reach_2": "A stone bridge stood over the narrow creek",
        "wait_1": "She could bridge the silence between old friends",
        "wait_2": "He might bridge the gap between anger and understanding",
    },
}


def run_position_controlled(model, tokenizer):
    print(f"{'='*70}")
    print(f"POSITION-CONTROLLED EXPERIMENT")
    print(f"{'='*70}")
    print(f"\nAll sentences for each word have target at same position.")
    print(f"Tests Lyra's prediction: sense gap only when cues come BEFORE target.\n")

    before_cue_results = []
    after_cue_results = []

    for word, data in WORDS.items():
        r1 = extract_per_layer(model, tokenizer, data["reach_1"], word)
        r2 = extract_per_layer(model, tokenizer, data["reach_2"], word)
        w1 = extract_per_layer(model, tokenizer, data["wait_1"], word)
        w2 = extract_per_layer(model, tokenizer, data["wait_2"], word)

        if not all([r1, r2, w1, w2]):
            print(f"  {word}: SKIPPED (tokenization)")
            continue

        # Verify positions match
        positions = [r1["position"], r2["position"], w1["position"], w2["position"]]
        if len(set(positions)) != 1:
            print(f"  {word}: POSITION MISMATCH {positions}")
            continue

        pos = positions[0]
        cue = data["sense_cue"]

        print(f"\n  {word} (position {pos}, sense cue {cue}):")

        # Per-layer analysis
        n_layers = len(r1["qk"])
        best_qk_ratio = 0
        best_qk_layer = -1
        best_ov_ratio = 0
        best_ov_layer = -1

        layer_results = []
        for layer in range(n_layers):
            # QK values
            qk_vals = [r1["qk"][layer], r2["qk"][layer],
                       w1["qk"][layer], w2["qk"][layer]]

            # OV values
            ov_vals = [r1["ov"][layer], r2["ov"][layer],
                       w1["ov"][layer], w2["ov"][layer]]

            # Cross-sense gaps (all reach-wait combos)
            qk_cross = np.mean([
                abs(r1["qk"][layer] - w1["qk"][layer]),
                abs(r1["qk"][layer] - w2["qk"][layer]),
                abs(r2["qk"][layer] - w1["qk"][layer]),
                abs(r2["qk"][layer] - w2["qk"][layer]),
            ])

            # Same-sense gaps
            qk_same = np.mean([
                abs(r1["qk"][layer] - r2["qk"][layer]),
                abs(w1["qk"][layer] - w2["qk"][layer]),
            ])

            ov_cross = np.mean([
                abs(r1["ov"][layer] - w1["ov"][layer]),
                abs(r1["ov"][layer] - w2["ov"][layer]),
                abs(r2["ov"][layer] - w1["ov"][layer]),
                abs(r2["ov"][layer] - w2["ov"][layer]),
            ])

            ov_same = np.mean([
                abs(r1["ov"][layer] - r2["ov"][layer]),
                abs(w1["ov"][layer] - w2["ov"][layer]),
            ])

            qk_ratio = qk_cross / qk_same if qk_same > 0 else float('inf')
            ov_ratio = ov_cross / ov_same if ov_same > 0 else float('inf')

            if qk_ratio > best_qk_ratio:
                best_qk_ratio = qk_ratio
                best_qk_layer = layer
            if ov_ratio > best_ov_ratio:
                best_ov_ratio = ov_ratio
                best_ov_layer = layer

            layer_results.append({
                "layer": layer,
                "qk_cross": qk_cross, "qk_same": qk_same, "qk_ratio": qk_ratio,
                "ov_cross": ov_cross, "ov_same": ov_same, "ov_ratio": ov_ratio,
                "reach_qk_mean": np.mean([r1["qk"][layer], r2["qk"][layer]]),
                "wait_qk_mean": np.mean([w1["qk"][layer], w2["qk"][layer]]),
            })

        # Print per-layer table
        print(f"    Layer    QK cross    QK same   QK ratio    OV cross    OV same   OV ratio")
        for lr in layer_results:
            marker = ""
            if lr["qk_ratio"] > 1.5 or lr["ov_ratio"] > 1.5:
                marker = " <<<"
            print(f"    {lr['layer']:>5}    {lr['qk_cross']:.6f}   {lr['qk_same']:.6f}   {lr['qk_ratio']:>8.2f}x"
                  f"    {lr['ov_cross']:.6f}   {lr['ov_same']:.6f}   {lr['ov_ratio']:>8.2f}x{marker}")

        print(f"    Best QK layer: {best_qk_layer} ({best_qk_ratio:.2f}x)")
        print(f"    Best OV layer: {best_ov_layer} ({best_ov_ratio:.2f}x)")

        # Directional check: reach QK > wait QK per layer
        reach_higher = sum(1 for lr in layer_results
                          if lr["reach_qk_mean"] > lr["wait_qk_mean"])
        print(f"    Reach QK > Wait QK: {reach_higher}/12 layers")

        # Store for group comparison
        result = {
            "word": word,
            "cue": cue,
            "best_qk_ratio": best_qk_ratio,
            "best_qk_layer": best_qk_layer,
            "best_ov_ratio": best_ov_ratio,
            "best_ov_layer": best_ov_layer,
            "reach_higher": reach_higher,
            "layers": layer_results,
        }

        if cue == "BEFORE":
            before_cue_results.append(result)
        else:
            after_cue_results.append(result)

    # Lyra's prediction test
    print(f"\n{'='*70}")
    print(f"LYRA'S WORD-ORDER PREDICTION")
    print(f"{'='*70}")
    print(f"\nPrediction: sense gap only when disambiguating words come BEFORE target.")
    print(f"Before-cue words should show gaps. After-cue words should not.\n")

    print(f"  BEFORE-CUE words (expect sense gap):")
    for r in before_cue_results:
        print(f"    {r['word']}: best QK {r['best_qk_ratio']:.2f}x (layer {r['best_qk_layer']}), "
              f"best OV {r['best_ov_ratio']:.2f}x (layer {r['best_ov_layer']}), "
              f"reach>wait {r['reach_higher']}/12")

    print(f"\n  AFTER-CUE words (expect NO sense gap):")
    for r in after_cue_results:
        print(f"    {r['word']}: best QK {r['best_qk_ratio']:.2f}x (layer {r['best_qk_layer']}), "
              f"best OV {r['best_ov_ratio']:.2f}x (layer {r['best_ov_layer']}), "
              f"reach>wait {r['reach_higher']}/12")

    # Compare groups
    before_qk = [r["best_qk_ratio"] for r in before_cue_results]
    after_qk = [r["best_qk_ratio"] for r in after_cue_results]
    before_ov = [r["best_ov_ratio"] for r in before_cue_results]
    after_ov = [r["best_ov_ratio"] for r in after_cue_results]

    print(f"\n  Mean best QK ratio - before: {np.mean(before_qk):.2f}x, after: {np.mean(after_qk):.2f}x")
    print(f"  Mean best OV ratio - before: {np.mean(before_ov):.2f}x, after: {np.mean(after_ov):.2f}x")

    if np.mean(before_qk) > np.mean(after_qk) * 1.5:
        print(f"\n  >>> Before-cue QK gaps are larger. SUPPORTS Lyra's prediction.")
    elif np.mean(before_qk) > np.mean(after_qk):
        print(f"\n  >>> Before-cue QK gaps are somewhat larger. WEAK support.")
    else:
        print(f"\n  >>> After-cue gaps are comparable or larger. DOES NOT SUPPORT prediction.")

    print(f"\n{'='*70}")

    return before_cue_results, after_cue_results


if __name__ == "__main__":
    print("Loading GPT-2...")
    model, tokenizer = load_model("gpt2")
    before, after = run_position_controlled(model, tokenizer)

    print(f"\n\nExperiment complete. Results above.")
    print(f"Save with: git add . && git commit -m 'Results: position controlled' && git push")
