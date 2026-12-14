"""
Bridge Deep Dive
Day 84 - Does 19.55x hold with more sentence pairs?

Bridge showed the strongest signal in position-controlled testing:
  QK: 19.55x at layer 7
  OV: 11.85x at layer 8

This script tests whether that holds with 6 reach and 6 wait
sentences, all at position 2, all with sense cues BEFORE target.

6 noun sentences x 6 verb sentences = 36 cross-sense pairs
15 noun-noun pairs + 15 verb-verb pairs = 30 same-sense pairs

If the signal holds across more pairs, it's not a sentence artifact.
If it collapses, two specific sentences were doing the work.
"""

import torch
import numpy as np
from probe_setup import load_model, extract_circuits


def extract_per_layer(model, tokenizer, sentence, word):
    """Extract QK and OV per layer."""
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


# All at position 2, sense cues BEFORE target
REACH = [  # bridge as noun (physical structure)
    "The old bridge stretched across the quiet river",
    "A stone bridge stood over the narrow creek",
    "The wooden bridge swayed in the winter wind",
    "A small bridge connected the two garden paths",
    "The iron bridge spanned the deep gorge below",
    "An ancient bridge arched over the still water",
]

WAIT = [  # bridge as verb (to connect/span)
    "She could bridge the silence between old friends",
    "He might bridge the gap between anger and understanding",
    "They would bridge the distance with honest words",
    "We should bridge the divide that grew each year",
    "You could bridge the rift before it grows too wide",
    "She would bridge the tension with a single word",
]


def run_bridge_deep(model, tokenizer):
    print(f"{'='*70}")
    print(f"BRIDGE DEEP DIVE: 6 reach x 6 wait, all position 2")
    print(f"{'='*70}\n")

    # Extract all measurements
    reach_data = []
    wait_data = []

    print("Reach (noun) sentences:")
    for i, sent in enumerate(REACH):
        d = extract_per_layer(model, tokenizer, sent, "bridge")
        if d:
            reach_data.append(d)
            print(f"  r{i+1}: pos={d['position']}")
        else:
            print(f"  r{i+1}: SKIPPED")

    print("\nWait (verb) sentences:")
    for i, sent in enumerate(WAIT):
        d = extract_per_layer(model, tokenizer, sent, "bridge")
        if d:
            wait_data.append(d)
            print(f"  w{i+1}: pos={d['position']}")
        else:
            print(f"  w{i+1}: SKIPPED")

    # Verify all positions match
    all_pos = [d["position"] for d in reach_data + wait_data]
    if len(set(all_pos)) != 1:
        print(f"\nWARNING: Position mismatch! {all_pos}")
    else:
        print(f"\nAll at position {all_pos[0]}. Position controlled.")

    n_layers = len(reach_data[0]["qk"])
    nr = len(reach_data)
    nw = len(wait_data)

    print(f"\n{nr} reach x {nw} wait = {nr*nw} cross-sense pairs")
    n_same_r = nr * (nr - 1) // 2
    n_same_w = nw * (nw - 1) // 2
    print(f"{n_same_r} reach-reach + {n_same_w} wait-wait = {n_same_r + n_same_w} same-sense pairs")

    # Per-layer analysis
    print(f"\n{'='*70}")
    print(f"PER-LAYER RESULTS")
    print(f"{'='*70}")
    print(f"\nLayer    QK cross    QK same   QK ratio    OV cross    OV same   OV ratio  R>W")

    layer_results = []
    for layer in range(n_layers):
        # All cross-sense pairs
        qk_cross_gaps = []
        ov_cross_gaps = []
        for r in reach_data:
            for w in wait_data:
                qk_cross_gaps.append(abs(r["qk"][layer] - w["qk"][layer]))
                ov_cross_gaps.append(abs(r["ov"][layer] - w["ov"][layer]))

        # All same-sense pairs (reach-reach and wait-wait)
        qk_same_gaps = []
        ov_same_gaps = []
        for i in range(nr):
            for j in range(i+1, nr):
                qk_same_gaps.append(abs(reach_data[i]["qk"][layer] - reach_data[j]["qk"][layer]))
                ov_same_gaps.append(abs(reach_data[i]["ov"][layer] - reach_data[j]["ov"][layer]))
        for i in range(nw):
            for j in range(i+1, nw):
                qk_same_gaps.append(abs(wait_data[i]["qk"][layer] - wait_data[j]["qk"][layer]))
                ov_same_gaps.append(abs(wait_data[i]["ov"][layer] - wait_data[j]["ov"][layer]))

        qk_cross = np.mean(qk_cross_gaps)
        qk_same = np.mean(qk_same_gaps)
        ov_cross = np.mean(ov_cross_gaps)
        ov_same = np.mean(ov_same_gaps)

        qk_ratio = qk_cross / qk_same if qk_same > 0 else float('inf')
        ov_ratio = ov_cross / ov_same if ov_same > 0 else float('inf')

        # Directional: reach QK > wait QK?
        reach_qk_mean = np.mean([r["qk"][layer] for r in reach_data])
        wait_qk_mean = np.mean([w["qk"][layer] for w in wait_data])
        direction = "R>W" if reach_qk_mean > wait_qk_mean else "W>R"

        marker = ""
        if qk_ratio > 1.5 or ov_ratio > 1.5:
            marker = " <<<"

        print(f"    {layer:>2}    {qk_cross:.6f}   {qk_same:.6f}   {qk_ratio:>8.2f}x"
              f"    {ov_cross:.6f}   {ov_same:.6f}   {ov_ratio:>8.2f}x  {direction}{marker}")

        layer_results.append({
            "layer": layer,
            "qk_cross": qk_cross, "qk_same": qk_same, "qk_ratio": qk_ratio,
            "ov_cross": ov_cross, "ov_same": ov_same, "ov_ratio": ov_ratio,
            "direction": direction,
        })

    # Summary
    print(f"\n{'='*70}")
    print(f"SUMMARY")
    print(f"{'='*70}")

    best_qk = max(layer_results, key=lambda x: x["qk_ratio"])
    best_ov = max(layer_results, key=lambda x: x["ov_ratio"] if x["ov_ratio"] != float('inf') else 0)

    print(f"\n  Best QK layer: {best_qk['layer']} ({best_qk['qk_ratio']:.2f}x)")
    print(f"  Best OV layer: {best_ov['layer']} ({best_ov['ov_ratio']:.2f}x)")

    strong_qk = sum(1 for lr in layer_results if lr["qk_ratio"] > 1.5)
    strong_ov = sum(1 for lr in layer_results if lr["ov_ratio"] > 1.5 and lr["ov_ratio"] != float('inf'))
    print(f"  Layers with QK ratio > 1.5x: {strong_qk}/12")
    print(f"  Layers with OV ratio > 1.5x: {strong_ov}/12")

    r_wins = sum(1 for lr in layer_results if lr["direction"] == "R>W")
    print(f"  Reach QK > Wait QK: {r_wins}/12 layers")

    # Statistical test per layer
    from scipy import stats
    print(f"\n  Per-layer Mann-Whitney U (cross > same):")
    for layer in range(n_layers):
        qk_cross_gaps = []
        qk_same_gaps = []
        for r in reach_data:
            for w in wait_data:
                qk_cross_gaps.append(abs(r["qk"][layer] - w["qk"][layer]))
        for i in range(nr):
            for j in range(i+1, nr):
                qk_same_gaps.append(abs(reach_data[i]["qk"][layer] - reach_data[j]["qk"][layer]))
        for i in range(nw):
            for j in range(i+1, nw):
                qk_same_gaps.append(abs(wait_data[i]["qk"][layer] - wait_data[j]["qk"][layer]))

        if len(qk_cross_gaps) > 1 and len(qk_same_gaps) > 1:
            u, p = stats.mannwhitneyu(qk_cross_gaps, qk_same_gaps, alternative="greater")
            sig = " *" if p < 0.05 else ""
            sig2 = " **" if p < 0.0083 else sig  # Bonferroni for 12
            print(f"    Layer {layer:>2} QK: U={u:.0f}, p={p:.4f}{sig2}")

    # Comparison to 2-pair result
    print(f"\n{'='*70}")
    print(f"COMPARISON TO 2-PAIR RESULT")
    print(f"{'='*70}")
    print(f"\n  2-pair result:  QK 19.55x (layer 7), OV 11.85x (layer 8)")
    print(f"  6-pair result:  QK {best_qk['qk_ratio']:.2f}x (layer {best_qk['layer']}), "
          f"OV {best_ov['ov_ratio']:.2f}x (layer {best_ov['layer']})")

    if best_qk['qk_ratio'] > 2:
        print(f"\n  Signal HOLDS with more data.")
    elif best_qk['qk_ratio'] > 1.2:
        print(f"\n  Signal weakens but persists with more data.")
    else:
        print(f"\n  Signal collapses. The 2-pair result was sentence-specific.")

    print(f"\n{'='*70}")
    return layer_results


if __name__ == "__main__":
    print("Loading GPT-2...")
    model, tokenizer = load_model("gpt2")
    results = run_bridge_deep(model, tokenizer)
    print(f"\n\nExperiment complete. Results above.")
