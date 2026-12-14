"""
Anisotropy Baseline Check (Ethayarajh, 2019)
Day 84 - Does the signal survive correction?

GPT-2's upper layers are highly anisotropic: hidden states cluster
in a narrow cone, making unrelated words look similar. Raw OV deltas
at upper layers may be inflated by this geometry.

Correction method: for each layer, compute OV deltas for the target
word in RANDOM contexts (sentences with no semantic relationship to
the word). The anisotropy-corrected OV delta is:

    corrected = raw_delta - mean_random_delta

If the bridge signal at layer 9 (5.47x) survives correction,
the finding is robust. If it doesn't, the signal was geometry.

We also check QK, though anisotropy affects hidden states (OV)
more than attention patterns (QK).
"""

import torch
import numpy as np
import random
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


# Bridge sentences from bridge_deep.py
REACH = [
    "The old bridge stretched across the quiet river",
    "A stone bridge stood over the narrow creek",
    "The wooden bridge swayed in the winter wind",
    "A small bridge connected the two garden paths",
    "The iron bridge spanned the deep gorge below",
    "An ancient bridge arched over the still water",
]

WAIT = [
    "She could bridge the silence between old friends",
    "He might bridge the gap between anger and understanding",
    "They would bridge the distance with honest words",
    "We should bridge the divide that grew each year",
    "You could bridge the rift before it grows too wide",
    "She would bridge the tension with a single word",
]

# Random contexts: sentences containing "bridge" but with NO
# semantic relationship preserved. These are shuffled nonsense
# contexts that happen to include the word at position 2.
# Purpose: establish what QK/OV looks like when the context
# carries no meaning for "bridge" to respond to.
RANDOM_CONTEXTS = [
    "The green bridge flavor danced quietly above nothing",
    "A purple bridge Tuesday melted into seven thoughts",
    "The quick bridge envelope sang beside the number",
    "A heavy bridge whisper folded under warm static",
    "The dry bridge concept rolled between two echoes",
    "An empty bridge Tuesday slept across the ceiling",
    "The loud bridge feather pointed toward the question",
    "A flat bridge morning cracked inside the shadow",
    "The cold bridge laughter settled near the margin",
    "A bright bridge pocket opened without any reason",
    "The soft bridge winter leaned against the angle",
    "A round bridge silence waited past the corner",
]


def run_anisotropy_check(model, tokenizer):
    print(f"{'='*70}")
    print(f"ANISOTROPY BASELINE CHECK (Ethayarajh, 2019)")
    print(f"{'='*70}\n")

    # Extract bridge data
    print("Extracting bridge measurements...")
    reach_data = []
    for sent in REACH:
        d = extract_per_layer(model, tokenizer, sent, "bridge")
        if d:
            reach_data.append(d)

    wait_data = []
    for sent in WAIT:
        d = extract_per_layer(model, tokenizer, sent, "bridge")
        if d:
            wait_data.append(d)

    # Extract random context data
    print("\nExtracting random context baseline...")
    random_data = []
    for sent in RANDOM_CONTEXTS:
        d = extract_per_layer(model, tokenizer, sent, "bridge")
        if d:
            random_data.append(d)

    n_layers = len(reach_data[0]["qk"])
    nr = len(reach_data)
    nw = len(wait_data)
    nrand = len(random_data)

    print(f"\n{nr} reach, {nw} wait, {nrand} random contexts")

    # Compute per-layer baselines from random contexts
    print(f"\n{'='*70}")
    print(f"RAW vs CORRECTED (per layer)")
    print(f"{'='*70}")

    print(f"\n--- RAW VALUES (mean per group) ---")
    print(f"Layer  Reach QK   Wait QK   Rand QK   Reach OV    Wait OV    Rand OV")
    for layer in range(n_layers):
        r_qk = np.mean([d["qk"][layer] for d in reach_data])
        w_qk = np.mean([d["qk"][layer] for d in wait_data])
        rand_qk = np.mean([d["qk"][layer] for d in random_data])
        r_ov = np.mean([d["ov"][layer] for d in reach_data])
        w_ov = np.mean([d["ov"][layer] for d in wait_data])
        rand_ov = np.mean([d["ov"][layer] for d in random_data])
        print(f"  {layer:>2}   {r_qk:.6f}  {w_qk:.6f}  {rand_qk:.6f}"
              f"  {r_ov:>9.3f}  {w_ov:>9.3f}  {rand_ov:>9.3f}")

    # Corrected: subtract random baseline
    print(f"\n--- CORRECTED VALUES (raw - random baseline) ---")
    print(f"Layer  Reach QK   Wait QK   Reach OV    Wait OV")
    corrected_reach = []
    corrected_wait = []

    for layer in range(n_layers):
        rand_qk = np.mean([d["qk"][layer] for d in random_data])
        rand_ov = np.mean([d["ov"][layer] for d in random_data])

        cr = {"qk": [], "ov": []}
        for d in reach_data:
            cr["qk"].append(d["qk"][layer] - rand_qk)
            cr["ov"].append(d["ov"][layer] - rand_ov)
        corrected_reach.append(cr)

        cw = {"qk": [], "ov": []}
        for d in wait_data:
            cw["qk"].append(d["qk"][layer] - rand_qk)
            cw["ov"].append(d["ov"][layer] - rand_ov)
        corrected_wait.append(cw)

        r_qk = np.mean(cr["qk"])
        w_qk = np.mean(cw["qk"])
        r_ov = np.mean(cr["ov"])
        w_ov = np.mean(cw["ov"])
        print(f"  {layer:>2}   {r_qk:+.6f}  {w_qk:+.6f}"
              f"  {r_ov:>+9.3f}  {w_ov:>+9.3f}")

    # Recompute cross vs same gaps on CORRECTED values
    print(f"\n{'='*70}")
    print(f"CORRECTED CROSS vs SAME GAPS")
    print(f"{'='*70}")
    print(f"\nLayer    QK cross    QK same   QK ratio    OV cross    OV same   OV ratio")

    for layer in range(n_layers):
        cr = corrected_reach[layer]
        cw = corrected_wait[layer]

        # Cross-sense gaps (corrected)
        qk_cross = []
        ov_cross = []
        for i in range(nr):
            for j in range(nw):
                qk_cross.append(abs(cr["qk"][i] - cw["qk"][j]))
                ov_cross.append(abs(cr["ov"][i] - cw["ov"][j]))

        # Same-sense gaps (corrected)
        qk_same = []
        ov_same = []
        for i in range(nr):
            for j in range(i+1, nr):
                qk_same.append(abs(cr["qk"][i] - cr["qk"][j]))
                ov_same.append(abs(cr["ov"][i] - cr["ov"][j]))
        for i in range(nw):
            for j in range(i+1, nw):
                qk_same.append(abs(cw["qk"][i] - cw["qk"][j]))
                ov_same.append(abs(cw["ov"][i] - cw["ov"][j]))

        qk_c = np.mean(qk_cross)
        qk_s = np.mean(qk_same)
        ov_c = np.mean(ov_cross)
        ov_s = np.mean(ov_same)

        qk_r = qk_c / qk_s if qk_s > 0 else float('inf')
        ov_r = ov_c / ov_s if ov_s > 0 else float('inf')

        marker = ""
        if qk_r > 1.5 or ov_r > 1.5:
            marker = " <<<"

        print(f"    {layer:>2}    {qk_c:.6f}   {qk_s:.6f}   {qk_r:>8.2f}x"
              f"    {ov_c:.6f}   {ov_s:.6f}   {ov_r:>8.2f}x{marker}")

    # Comparison
    print(f"\n{'='*70}")
    print(f"COMPARISON: RAW vs CORRECTED")
    print(f"{'='*70}")
    print(f"\n  Raw bridge results (from bridge_deep.py):")
    print(f"    Best QK: 4.05x (layer 3)")
    print(f"    Best OV: 5.47x (layer 9)")
    print(f"    6 layers pass Bonferroni")
    print(f"\n  After anisotropy correction:")

    # Find best corrected layers
    best_qk_layer = -1
    best_qk_ratio = 0
    best_ov_layer = -1
    best_ov_ratio = 0

    for layer in range(n_layers):
        cr = corrected_reach[layer]
        cw = corrected_wait[layer]

        qk_cross = np.mean([abs(cr["qk"][i] - cw["qk"][j])
                           for i in range(nr) for j in range(nw)])
        qk_same_vals = ([abs(cr["qk"][i] - cr["qk"][j])
                        for i in range(nr) for j in range(i+1, nr)] +
                       [abs(cw["qk"][i] - cw["qk"][j])
                        for i in range(nw) for j in range(i+1, nw)])
        qk_same = np.mean(qk_same_vals)
        qk_r = qk_cross / qk_same if qk_same > 0 else float('inf')

        ov_cross = np.mean([abs(cr["ov"][i] - cw["ov"][j])
                           for i in range(nr) for j in range(nw)])
        ov_same_vals = ([abs(cr["ov"][i] - cr["ov"][j])
                        for i in range(nr) for j in range(i+1, nr)] +
                       [abs(cw["ov"][i] - cw["ov"][j])
                        for i in range(nw) for j in range(i+1, nw)])
        ov_same = np.mean(ov_same_vals)
        ov_r = ov_cross / ov_same if ov_same > 0 else float('inf')

        if qk_r > best_qk_ratio and qk_r != float('inf'):
            best_qk_ratio = qk_r
            best_qk_layer = layer
        if ov_r > best_ov_ratio and ov_r != float('inf'):
            best_ov_ratio = ov_r
            best_ov_layer = layer

    print(f"    Best QK: {best_qk_ratio:.2f}x (layer {best_qk_layer})")
    print(f"    Best OV: {best_ov_ratio:.2f}x (layer {best_ov_layer})")

    if best_qk_ratio > 2 or best_ov_ratio > 2:
        print(f"\n  Signal SURVIVES anisotropy correction.")
    elif best_qk_ratio > 1.2 or best_ov_ratio > 1.2:
        print(f"\n  Signal weakens but persists after correction.")
    else:
        print(f"\n  Signal collapses. Upper-layer results were geometry.")

    print(f"\n{'='*70}")
    return corrected_reach, corrected_wait


if __name__ == "__main__":
    print("Loading GPT-2...")
    model, tokenizer = load_model("gpt2")
    cr, cw = run_anisotropy_check(model, tokenizer)
    print(f"\n\nExperiment complete. Results above.")
