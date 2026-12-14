"""
Separated Components Probe - Day 84
Lyra's Dec 12 recommendation: report QK and OV independently, per layer.

The sel ratio (QK/(QK+OV)) collapsed two signals into one number.
If QK goes up and OV goes up by the same amount, the ratio stays flat
even though both changed. This script pulls them apart.

For each word, for each sentence:
  - QK incoming per layer (12 layers)
  - OV delta per layer (12 layers)
  - No ratio until the components are understood

Then: per-layer same-vs-same control. Does the cross-sense gap exceed
the same-sense gap at SPECIFIC layers, even when it doesn't on average?
"""

import numpy as np
from probe_setup import load_model, extract_circuits

# Same 6 words and sentences from control_samevsame.py
WORDS = {
    "light": {
        "reach_1": "The light filled the room through the window",
        "reach_2": "She turned on the light above the kitchen table",
        "wait_1": "She felt light after setting down what she carried",
        "wait_2": "His heart grew light when he heard she was safe",
    },
    "sharp": {
        "reach_1": "The sharp knife cut through the bread easily",
        "reach_2": "He picked up the sharp blade from the counter",
        "wait_1": "There was a sharp pain in losing what could not return",
        "wait_2": "A sharp awareness settled over her as the truth arrived",
    },
    "root": {
        "reach_1": "The root of the tree broke through the sidewalk",
        "reach_2": "She pulled the root out of the garden soil",
        "wait_1": "She needed to find the root of why it kept happening",
        "wait_2": "The root of the problem was older than anyone remembered",
    },
    "current": {
        "reach_1": "The current in the river was strong today",
        "reach_2": "The current pulled the boat downstream quickly",
        "wait_1": "The current state of things could not hold much longer",
        "wait_2": "His current understanding of the situation was incomplete",
    },
    "weight": {
        "reach_1": "The weight of the box made it hard to lift",
        "reach_2": "She checked the weight of the package on the scale",
        "wait_1": "The weight of the decision sat with her for days",
        "wait_2": "He carried the weight of knowing and not being able to speak",
    },
    "bridge": {
        "reach_1": "They walked across the bridge over the river",
        "reach_2": "The old stone bridge connected the two sides of town",
        "wait_1": "She tried to bridge the distance that had grown between them",
        "wait_2": "He wanted to bridge the gap between what he meant and what she heard",
    },
}

NUM_LAYERS = 12  # GPT-2


def extract_per_layer(model, tokenizer, sentence, word):
    """
    Extract QK incoming and OV delta per layer for a word in context.
    Returns dict with qk_per_layer (list of 12) and ov_per_layer (list of 12),
    or None if tokenization fails.
    """
    data = extract_circuits(model, tokenizer, sentence, word)
    if not data:
        return None

    # QK incoming per layer: mean across heads within each layer
    qk_per_layer = []
    for layer in data["layers"]:
        layer_qk = np.mean([h["qk_incoming"] for h in layer["heads"]])
        qk_per_layer.append(layer_qk)

    # OV delta per layer (already per-layer in the data)
    ov_per_layer = data["ov_deltas"]

    return {
        "qk": qk_per_layer,
        "ov": ov_per_layer,
        "position": data["position"],
    }


def print_per_layer_profile(label, qk_layers, ov_layers):
    """Print a compact per-layer profile."""
    print(f"    {label}:")
    print(f"      QK: {' '.join(f'{v:.5f}' for v in qk_layers)}")
    print(f"      OV: {' '.join(f'{v:.5f}' for v in ov_layers)}")


def run_separated(model, tokenizer):
    print(f"{'='*70}")
    print(f"SEPARATED COMPONENTS: QK and OV per layer, no ratio")
    print(f"{'='*70}")
    print(f"\n12 layers. QK = attention TO word. OV = hidden state change.")
    print(f"Layer 0 = earliest, Layer 11 = latest.\n")

    # Collect per-layer gaps across all words
    # For each layer: list of (cross_gap, same_gap) pairs
    all_qk_cross_by_layer = [[] for _ in range(NUM_LAYERS)]
    all_qk_same_by_layer = [[] for _ in range(NUM_LAYERS)]
    all_ov_cross_by_layer = [[] for _ in range(NUM_LAYERS)]
    all_ov_same_by_layer = [[] for _ in range(NUM_LAYERS)]

    # Track which layers show reach > wait consistently
    qk_reach_higher_by_layer = [0 for _ in range(NUM_LAYERS)]
    ov_reach_higher_by_layer = [0 for _ in range(NUM_LAYERS)]

    for word, contexts in WORDS.items():
        r1 = extract_per_layer(model, tokenizer, contexts["reach_1"], word)
        r2 = extract_per_layer(model, tokenizer, contexts["reach_2"], word)
        w1 = extract_per_layer(model, tokenizer, contexts["wait_1"], word)
        w2 = extract_per_layer(model, tokenizer, contexts["wait_2"], word)

        if not all([r1, r2, w1, w2]):
            print(f"\n  {word}: SKIPPED (tokenization)")
            continue

        print(f"\n  {word}: (positions: r1={r1['position']}, r2={r2['position']}, "
              f"w1={w1['position']}, w2={w2['position']})")

        print_per_layer_profile("Reach 1", r1["qk"], r1["ov"])
        print_per_layer_profile("Reach 2", r2["qk"], r2["ov"])
        print_per_layer_profile("Wait 1 ", w1["qk"], w1["ov"])
        print_per_layer_profile("Wait 2 ", w2["qk"], w2["ov"])

        # Per-layer analysis
        print(f"\n    Per-layer gaps (cross vs same):")
        print(f"    {'Layer':>5}  {'QK cross':>10} {'QK same':>10} {'QK ratio':>10}  "
              f"{'OV cross':>10} {'OV same':>10} {'OV ratio':>10}")

        for layer in range(NUM_LAYERS):
            # Same-sense gaps
            qk_rr = abs(r1["qk"][layer] - r2["qk"][layer])
            qk_ww = abs(w1["qk"][layer] - w2["qk"][layer])
            qk_same = np.mean([qk_rr, qk_ww])

            ov_rr = abs(r1["ov"][layer] - r2["ov"][layer])
            ov_ww = abs(w1["ov"][layer] - w2["ov"][layer])
            ov_same = np.mean([ov_rr, ov_ww])

            # Cross-sense gaps (all 4 pairings)
            qk_cross_gaps = [
                abs(r1["qk"][layer] - w1["qk"][layer]),
                abs(r1["qk"][layer] - w2["qk"][layer]),
                abs(r2["qk"][layer] - w1["qk"][layer]),
                abs(r2["qk"][layer] - w2["qk"][layer]),
            ]
            qk_cross = np.mean(qk_cross_gaps)

            ov_cross_gaps = [
                abs(r1["ov"][layer] - w1["ov"][layer]),
                abs(r1["ov"][layer] - w2["ov"][layer]),
                abs(r2["ov"][layer] - w1["ov"][layer]),
                abs(r2["ov"][layer] - w2["ov"][layer]),
            ]
            ov_cross = np.mean(ov_cross_gaps)

            # Ratios
            qk_ratio = qk_cross / qk_same if qk_same > 0 else float('inf')
            ov_ratio = ov_cross / ov_same if ov_same > 0 else float('inf')

            marker = ""
            if qk_ratio > 2 or ov_ratio > 2:
                marker = " <<<"

            print(f"    {layer:>5}  {qk_cross:>10.6f} {qk_same:>10.6f} {qk_ratio:>10.2f}x  "
                  f"{ov_cross:>10.6f} {ov_same:>10.6f} {ov_ratio:>10.2f}x{marker}")

            # Accumulate
            all_qk_cross_by_layer[layer].append(qk_cross)
            all_qk_same_by_layer[layer].append(qk_same)
            all_ov_cross_by_layer[layer].append(ov_cross)
            all_ov_same_by_layer[layer].append(ov_same)

            # Directional check: mean reach QK > mean wait QK?
            mean_reach_qk = np.mean([r1["qk"][layer], r2["qk"][layer]])
            mean_wait_qk = np.mean([w1["qk"][layer], w2["qk"][layer]])
            if mean_reach_qk > mean_wait_qk:
                qk_reach_higher_by_layer[layer] += 1

            mean_reach_ov = np.mean([r1["ov"][layer], r2["ov"][layer]])
            mean_wait_ov = np.mean([w1["ov"][layer], w2["ov"][layer]])
            if mean_reach_ov > mean_wait_ov:
                ov_reach_higher_by_layer[layer] += 1

    # ================================================================
    # SUMMARY
    # ================================================================
    print(f"\n\n{'='*70}")
    print(f"PER-LAYER SUMMARY ACROSS ALL WORDS")
    print(f"{'='*70}")

    print(f"\n{'Layer':>5}  {'QK cross':>10} {'QK same':>10} {'QK ratio':>10}  "
          f"{'OV cross':>10} {'OV same':>10} {'OV ratio':>10}  "
          f"{'QK R>W':>6} {'OV R>W':>6}")

    best_qk_layer = -1
    best_qk_ratio = 0
    best_ov_layer = -1
    best_ov_ratio = 0

    for layer in range(NUM_LAYERS):
        mean_qk_cross = np.mean(all_qk_cross_by_layer[layer])
        mean_qk_same = np.mean(all_qk_same_by_layer[layer])
        mean_ov_cross = np.mean(all_ov_cross_by_layer[layer])
        mean_ov_same = np.mean(all_ov_same_by_layer[layer])

        qk_ratio = mean_qk_cross / mean_qk_same if mean_qk_same > 0 else float('inf')
        ov_ratio = mean_ov_cross / mean_ov_same if mean_ov_same > 0 else float('inf')

        marker = ""
        if qk_ratio > 1.5 or ov_ratio > 1.5:
            marker = " <<<"

        print(f"  {layer:>5}  {mean_qk_cross:>10.6f} {mean_qk_same:>10.6f} {qk_ratio:>10.2f}x  "
              f"{mean_ov_cross:>10.6f} {mean_ov_same:>10.6f} {ov_ratio:>10.2f}x  "
              f"{qk_reach_higher_by_layer[layer]:>4}/6 {ov_reach_higher_by_layer[layer]:>4}/6{marker}")

        if qk_ratio > best_qk_ratio:
            best_qk_ratio = qk_ratio
            best_qk_layer = layer
        if ov_ratio > best_ov_ratio:
            best_ov_ratio = ov_ratio
            best_ov_layer = layer

    print(f"\n  Best QK layer: {best_qk_layer} (ratio {best_qk_ratio:.2f}x)")
    print(f"  Best OV layer: {best_ov_layer} (ratio {best_ov_ratio:.2f}x)")

    # Directional consistency
    print(f"\n  Directional consistency (reach > wait):")
    print(f"    QK: layers where 6/6 words agree: "
          f"{[l for l in range(NUM_LAYERS) if qk_reach_higher_by_layer[l] == 6]}")
    print(f"    QK: layers where 5+/6 words agree: "
          f"{[l for l in range(NUM_LAYERS) if qk_reach_higher_by_layer[l] >= 5]}")
    print(f"    OV: layers where 6/6 words agree: "
          f"{[l for l in range(NUM_LAYERS) if ov_reach_higher_by_layer[l] == 6]}")
    print(f"    OV: layers where 5+/6 words agree: "
          f"{[l for l in range(NUM_LAYERS) if ov_reach_higher_by_layer[l] >= 5]}")

    # Verdict
    print(f"\n{'='*70}")
    if best_qk_ratio > 2 or best_ov_ratio > 2:
        print(f"SIGNAL FOUND: At least one layer shows cross > 2x same.")
        print(f"The averaged ratio (0.81x) may have been hiding a layer-specific signal.")
    elif best_qk_ratio > 1.5 or best_ov_ratio > 1.5:
        print(f"POSSIBLE SIGNAL: At least one layer shows cross > 1.5x same.")
        print(f"Worth investigating further with more words.")
    else:
        print(f"NO LAYER-SPECIFIC SIGNAL: Even per-layer, cross does not exceed same.")
        print(f"The sel ratio failure is not due to layer averaging.")
    print(f"{'='*70}")


if __name__ == "__main__":
    print("Loading GPT-2...")
    model, tokenizer = load_model("gpt2")
    run_separated(model, tokenizer)
    print(f"\n\nDone. Compare layers to find where the signal lives.")
