"""
Ghost Measures: After-word entropy, ghost overlap, ghost mass
Day 84 - What happens to the residual stream at the output

Three measures of what the model predicts AFTER the target word:

1. After-word entropy: how uncertain the model is about what comes next.
   High entropy = the word hasn't resolved yet, multiple futures alive.

2. Ghost overlap: Jaccard similarity of top-10 predicted tokens between
   two contexts. If the same word in two senses predicts different
   next-words, the senses are steering the output differently.

3. Ghost mass: 1 - top-1 probability. How much probability is NOT on
   the best guess. High ghost mass = the residual stream is spreading
   its bets across alternatives.

Hypothesis: polysemous words in different senses should produce
different ghost profiles. The residual stream carries different
possible futures depending on what the word means.

Uses the same position-controlled sentences from position_controlled.py.
"""

import torch
import numpy as np
from probe_setup import load_model, extract_circuits
from scipy.stats import entropy as scipy_entropy


def extract_ghost(model, tokenizer, sentence, word):
    """Extract ghost measures at the position AFTER the target word."""
    inputs = tokenizer(sentence, return_tensors="pt")
    tokens = tokenizer.encode(sentence)
    token_strings = [tokenizer.decode([t]) for t in tokens]

    # Find target position
    positions = []
    for i, ts in enumerate(token_strings):
        if word.lower() in ts.strip().lower():
            positions.append(i)

    if not positions:
        return None

    target_pos = positions[0]
    after_pos = target_pos + 1

    if after_pos >= len(tokens):
        return None  # target is last token, no after-word

    with torch.no_grad():
        outputs = model(**inputs)

    # Logits at the position AFTER the target word
    logits = outputs.logits[0, target_pos]  # predicting after_pos token
    probs = torch.softmax(logits, dim=-1)

    # 1. After-word entropy
    probs_np = probs.numpy()
    # Filter out zero probs for entropy calculation
    nonzero = probs_np[probs_np > 0]
    ent = scipy_entropy(nonzero, base=2)

    # 2. Top-10 predicted tokens (for ghost overlap)
    top10_indices = torch.topk(probs, 10).indices.tolist()
    top10_tokens = set(top10_indices)
    top10_words = [tokenizer.decode([idx]).strip() for idx in top10_indices]

    # 3. Ghost mass: 1 - top-1 probability
    top1_prob = probs.max().item()
    ghost_mass = 1.0 - top1_prob

    # 4. Top-1 prediction (for display)
    top1_idx = probs.argmax().item()
    top1_word = tokenizer.decode([top1_idx]).strip()

    return {
        "entropy": ent,
        "ghost_mass": ghost_mass,
        "top10_set": top10_tokens,
        "top10_words": top10_words,
        "top1_word": top1_word,
        "top1_prob": top1_prob,
        "position": target_pos,
        "after_token": token_strings[after_pos] if after_pos < len(token_strings) else "?",
    }


def jaccard(set1, set2):
    """Jaccard similarity between two sets."""
    intersection = len(set1 & set2)
    union = len(set1 | set2)
    return intersection / union if union > 0 else 0


# Position-controlled sentences (same as position_controlled.py)
WORDS = {
    "light": {
        "sense_cue": "BEFORE",
        "reach_1": "The warm light filled the room from above",
        "reach_2": "A bright light hung over the kitchen table",
        "wait_1": "She felt light after letting go of everything",
        "wait_2": "He seemed light once the burden was gone",
    },
    "sharp": {
        "sense_cue": "AFTER",
        "reach_1": "The very sharp edge sliced through the paper",
        "reach_2": "A quite sharp blade sat on the counter",
        "wait_1": "There was sharp grief in losing what mattered",
        "wait_2": "A very sharp awareness settled into her mind",
    },
    "root": {
        "sense_cue": "AFTER",
        "reach_1": "The root of the oak split the sidewalk",
        "reach_2": "A root from the elm pushed through soil",
        "wait_1": "The root of the trouble was years old",
        "wait_2": "The root of her doubt ran very deep",
    },
    "current": {
        "sense_cue": "AFTER",
        "reach_1": "The current in the river was strong today",
        "reach_2": "The current of the stream moved the leaves",
        "wait_1": "The current state of things felt uncertain",
        "wait_2": "The current plan was not going to last",
    },
    "weight": {
        "sense_cue": "AFTER",
        "reach_1": "The weight of the stone made it hard to move",
        "reach_2": "The weight of the crate surprised everyone",
        "wait_1": "The weight of the choice sat with her all week",
        "wait_2": "The weight of silence filled the entire room",
    },
    "bridge": {
        "sense_cue": "BEFORE",
        "reach_1": "The old bridge stretched across the quiet river",
        "reach_2": "A stone bridge stood over the narrow creek",
        "wait_1": "She could bridge the silence between old friends",
        "wait_2": "He might bridge the gap between anger and understanding",
    },
}

# Anchor words
ANCHORS = {
    "hello": {
        "sense_cue": "CONTEXT",
        "reach_1": "She said hello to the neighbor across the fence",
        "reach_2": "He waved hello from the other side of the street",
        "wait_1": "She thought hello is anyone actually listening to me",
        "wait_2": "He muttered hello what do we have here then",
    },
    "world": {
        "sense_cue": "AFTER",
        "reach_1": "The world spun slowly through the dark of space",
        "reach_2": "The world looked blue and green from far above",
        "wait_1": "The world of finance had its own strange rules",
        "wait_2": "The world of dreams felt more solid than waking",
    },
}


def run_ghost_measures(model, tokenizer):
    print(f"{'='*70}")
    print(f"GHOST MEASURES: Entropy, Overlap, Mass")
    print(f"{'='*70}")
    print(f"\nWhat does the model predict AFTER the target word?")
    print(f"Different senses should produce different ghost profiles.\n")

    all_words = {**WORDS, **ANCHORS}

    for word, data in all_words.items():
        cue = data["sense_cue"]
        r1 = extract_ghost(model, tokenizer, data["reach_1"], word)
        r2 = extract_ghost(model, tokenizer, data["reach_2"], word)
        w1 = extract_ghost(model, tokenizer, data["wait_1"], word)
        w2 = extract_ghost(model, tokenizer, data["wait_2"], word)

        if not all([r1, r2, w1, w2]):
            print(f"  {word}: SKIPPED")
            continue

        print(f"\n  {word} (sense cue {cue}):")
        print(f"    Reach 1: entropy={r1['entropy']:.3f}  ghost_mass={r1['ghost_mass']:.4f}  top1='{r1['top1_word']}' ({r1['top1_prob']:.3f})")
        print(f"             top10: {r1['top10_words']}")
        print(f"    Reach 2: entropy={r2['entropy']:.3f}  ghost_mass={r2['ghost_mass']:.4f}  top1='{r2['top1_word']}' ({r2['top1_prob']:.3f})")
        print(f"             top10: {r2['top10_words']}")
        print(f"    Wait  1: entropy={w1['entropy']:.3f}  ghost_mass={w1['ghost_mass']:.4f}  top1='{w1['top1_word']}' ({w1['top1_prob']:.3f})")
        print(f"             top10: {w1['top10_words']}")
        print(f"    Wait  2: entropy={w2['entropy']:.3f}  ghost_mass={w2['ghost_mass']:.4f}  top1='{w2['top1_word']}' ({w2['top1_prob']:.3f})")
        print(f"             top10: {w2['top10_words']}")

        # Ghost overlap: Jaccard similarity
        # Same-sense overlap (should be higher)
        rr_overlap = jaccard(r1["top10_set"], r2["top10_set"])
        ww_overlap = jaccard(w1["top10_set"], w2["top10_set"])
        same_overlap = np.mean([rr_overlap, ww_overlap])

        # Cross-sense overlap (should be lower if senses steer differently)
        cross_overlaps = [
            jaccard(r1["top10_set"], w1["top10_set"]),
            jaccard(r1["top10_set"], w2["top10_set"]),
            jaccard(r2["top10_set"], w1["top10_set"]),
            jaccard(r2["top10_set"], w2["top10_set"]),
        ]
        cross_overlap = np.mean(cross_overlaps)

        print(f"    ---")
        print(f"    Ghost overlap (Jaccard of top-10):")
        print(f"      Reach-Reach: {rr_overlap:.3f}")
        print(f"      Wait-Wait:   {ww_overlap:.3f}")
        print(f"      Mean same:   {same_overlap:.3f}")
        print(f"      Mean cross:  {cross_overlap:.3f}")

        if same_overlap > cross_overlap * 1.2:
            print(f"      >>> Same-sense overlap HIGHER. Senses steer differently.")
        elif cross_overlap > same_overlap * 1.2:
            print(f"      >>> Cross-sense overlap higher. Senses predict similarly.")
        else:
            print(f"      >>> Overlaps comparable. Ghost doesn't distinguish senses.")

        # Entropy comparison
        reach_entropy = np.mean([r1["entropy"], r2["entropy"]])
        wait_entropy = np.mean([w1["entropy"], w2["entropy"]])
        print(f"    Entropy:")
        print(f"      Mean reach: {reach_entropy:.3f}")
        print(f"      Mean wait:  {wait_entropy:.3f}")
        print(f"      Difference: {abs(reach_entropy - wait_entropy):.3f}")

        # Ghost mass comparison
        reach_mass = np.mean([r1["ghost_mass"], r2["ghost_mass"]])
        wait_mass = np.mean([w1["ghost_mass"], w2["ghost_mass"]])
        print(f"    Ghost mass:")
        print(f"      Mean reach: {reach_mass:.4f}")
        print(f"      Mean wait:  {wait_mass:.4f}")
        print(f"      Difference: {abs(reach_mass - wait_mass):.4f}")

    # Summary
    print(f"\n{'='*70}")
    print(f"GHOST MEASURES SUMMARY")
    print(f"{'='*70}")
    print(f"\nIf ghost overlap is consistently lower for cross-sense pairs,")
    print(f"the residual stream is producing different possible futures")
    print(f"depending on what the word means.")
    print(f"\nIf entropy differs between reach and wait, one sense resolves")
    print(f"more confidently than the other.")
    print(f"\nIf ghost mass differs, one sense spreads probability more widely.")
    print(f"\nThese measures capture what QK and OV cannot: the OUTPUT")
    print(f"consequences of meaning, not just the internal processing.")
    print(f"{'='*70}")


if __name__ == "__main__":
    print("Loading GPT-2...")
    model, tokenizer = load_model("gpt2")
    run_ghost_measures(model, tokenizer)
    print(f"\n\nExperiment complete. Results above.")
