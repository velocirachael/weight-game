"""
Lyra's Control #1: The test that could sink it.

If two LITERAL sentences for the same word (reach vs reach) show a gap
comparable to a literal-vs-figurative pair (reach vs wait), then the
probe is reading the sentences, not the senses.

Three conditions per word:
1. Reach vs Reach: two literal/surface sentences, same sense
2. Wait vs Wait: two figurative/deep sentences, same sense
3. Reach vs Wait: one literal, one figurative (our original test)

If the probe works: reach-reach gap << reach-wait gap
If the probe is broken: reach-reach gap ≈ reach-wait gap

This is the control that validates or invalidates the 6/6 finding.
"""

import torch
import numpy as np
from probe_setup import load_model, extract_circuits


def measure(model, tokenizer, sentence, word):
    data = extract_circuits(model, tokenizer, sentence, word)
    if not data:
        return None
    qk = np.mean([h["qk_incoming"] for layer in data["layers"] for h in layer["heads"]])
    ov = np.mean(data["ov_deltas"])
    sel = qk / (qk + ov) if (qk + ov) > 0 else 0
    return {"qk": qk, "ov": ov, "sel": sel}


# Same words as the original 6, with TWO contexts per sense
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


def run_controls(model, tokenizer):
    print(f"{'='*70}")
    print(f"LYRA'S CONTROL #1: SAME-SENSE GAPS vs CROSS-SENSE GAPS")
    print(f"{'='*70}")
    print(f"\nIf reach-reach gap ≈ reach-wait gap, the probe is broken.")
    print(f"If reach-reach gap << reach-wait gap, the probe detects meaning.\n")

    results = []

    for word, contexts in WORDS.items():
        r1 = measure(model, tokenizer, contexts["reach_1"], word)
        r2 = measure(model, tokenizer, contexts["reach_2"], word)
        w1 = measure(model, tokenizer, contexts["wait_1"], word)
        w2 = measure(model, tokenizer, contexts["wait_2"], word)

        if not all([r1, r2, w1, w2]):
            print(f"\n  {word}: SKIPPED (tokenization)")
            continue

        # Three gap measurements
        reach_reach_gap = abs(r1["sel"] - r2["sel"])
        wait_wait_gap = abs(w1["sel"] - w2["sel"])
        reach_wait_gap = abs(r1["sel"] - w1["sel"])  # original pairing

        # Also compute the average cross-sense gap (all reach-wait combos)
        cross_gaps = [
            abs(r1["sel"] - w1["sel"]),
            abs(r1["sel"] - w2["sel"]),
            abs(r2["sel"] - w1["sel"]),
            abs(r2["sel"] - w2["sel"]),
        ]
        mean_cross_gap = np.mean(cross_gaps)

        # Same-sense average
        same_gaps = [reach_reach_gap, wait_wait_gap]
        mean_same_gap = np.mean(same_gaps)

        # Ratio: how much bigger is the cross-sense gap?
        ratio = mean_cross_gap / mean_same_gap if mean_same_gap > 0 else float('inf')

        print(f"\n  {word}:")
        print(f"    Reach 1: sel={r1['sel']:.6f}")
        print(f"    Reach 2: sel={r2['sel']:.6f}")
        print(f"    Wait 1:  sel={w1['sel']:.6f}")
        print(f"    Wait 2:  sel={w2['sel']:.6f}")
        print(f"    ---")
        print(f"    Reach-Reach gap: {reach_reach_gap:.6f}  (same sense)")
        print(f"    Wait-Wait gap:   {wait_wait_gap:.6f}  (same sense)")
        print(f"    Mean same-sense: {mean_same_gap:.6f}")
        print(f"    Mean cross-sense: {mean_cross_gap:.6f}")
        print(f"    Ratio (cross/same): {ratio:.2f}x")

        if ratio > 2:
            print(f"    >>> Cross-sense gap is {ratio:.1f}x larger. SUPPORTS probe validity.")
        elif ratio > 1:
            print(f"    >>> Cross-sense gap is larger but only {ratio:.1f}x. WEAK support.")
        else:
            print(f"    >>> Same-sense gap is comparable or larger. PROBE MAY BE BROKEN.")

        results.append({
            "word": word,
            "reach_reach": reach_reach_gap,
            "wait_wait": wait_wait_gap,
            "mean_same": mean_same_gap,
            "mean_cross": mean_cross_gap,
            "ratio": ratio,
            "r1": r1["sel"], "r2": r2["sel"],
            "w1": w1["sel"], "w2": w2["sel"],
        })

    # Summary
    print(f"\n{'='*70}")
    print(f"SUMMARY")
    print(f"{'='*70}")

    all_same = [r["mean_same"] for r in results]
    all_cross = [r["mean_cross"] for r in results]
    all_ratios = [r["ratio"] for r in results]

    print(f"\n  Mean same-sense gap:  {np.mean(all_same):.6f}")
    print(f"  Mean cross-sense gap: {np.mean(all_cross):.6f}")
    print(f"  Mean ratio:           {np.mean(all_ratios):.2f}x")
    print(f"  Median ratio:         {np.median(all_ratios):.2f}x")

    # How many words pass?
    passing = sum(1 for r in all_ratios if r > 1.5)
    print(f"\n  Words where cross > 1.5x same: {passing}/{len(results)}")

    # Permutation-style check: are reach values consistently higher than wait?
    reach_higher = sum(1 for r in results
                       if (r["r1"] + r["r2"])/2 > (r["w1"] + r["w2"])/2)
    print(f"  Words where mean reach > mean wait: {reach_higher}/{len(results)}")

    # Statistical test
    from scipy import stats
    u_stat, p_value = stats.mannwhitneyu(all_cross, all_same, alternative="greater")
    print(f"\n  Mann-Whitney U (cross > same): U={u_stat:.1f}, p={p_value:.4f}", end="")
    if p_value < 0.05:
        print(f" * SIGNIFICANT")
    else:
        print(f" (not significant)")

    # Verdict
    print(f"\n{'='*70}")
    if np.mean(all_ratios) > 2 and passing >= 4:
        print(f"VERDICT: Probe appears to detect meaning, not sentence structure.")
        print(f"Cross-sense gaps are consistently larger than same-sense gaps.")
    elif np.mean(all_ratios) > 1.2:
        print(f"VERDICT: Weak evidence. Cross-sense gaps are somewhat larger.")
        print(f"More data needed before claiming the probe detects meaning.")
    else:
        print(f"VERDICT: Probe may be reading sentences, not senses.")
        print(f"The 6/6 finding should be treated with caution.")
    print(f"{'='*70}")

    return results


if __name__ == "__main__":
    model, tokenizer = load_model("gpt2")
    results = run_controls(model, tokenizer)
