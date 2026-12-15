"""
Weight Game: interp-engine Validation Script
Day 85 - December 15, 2026

Validates our hand-built probe measurements against interp-engine's
standardized hook points. If the numbers match, we can scale to
50+ words and bigger models using their infrastructure.

Also captures MLP contributions (mlp_out) which our probe hasn't
measured yet.

Requirements: pip install interp-engine (eager backend, no CUDA needed)
"""

import torch
import numpy as np
from interp_engine import load_model, capture, Address
from transformers import AutoTokenizer


def load_gpt2():
    """Load GPT-2 via interp-engine eager backend."""
    print("Loading GPT-2 via interp-engine (eager)...")
    model = load_model("gpt2", backend="eager")
    tokenizer = AutoTokenizer.from_pretrained("gpt2")
    print(f"Loaded. Points available: {len(model.points())}")
    return model, tokenizer


def find_target_position(tokenizer, text, target_word):
    """Find token position of target word."""
    tokens = tokenizer.tokenize(text)
    # GPT-2 prepends space as 'G' character
    target_variants = [target_word, f"G{target_word}", f" {target_word}"]
    for i, tok in enumerate(tokens):
        clean = tok.replace("G", " ").strip()
        if clean.lower() == target_word.lower():
            return i, tokens
    # Fallback: substring match
    for i, tok in enumerate(tokens):
        if target_word.lower() in tok.lower():
            return i, tokens
    return None, tokens


def capture_all_layers(model, tokenizer, text, target_word):
    """
    Capture QK scores, attention output, residual stream, and MLP output
    at every layer for the target word.
    """
    tokens = tokenizer(text, return_tensors="pt")["input_ids"]
    pos, tok_list = find_target_position(tokenizer, text, target_word)

    if pos is None:
        print(f"  WARNING: '{target_word}' not found in: {tok_list}")
        return None

    # Build address list for all 12 layers
    points = []
    for layer in range(12):
        points.append(Address("attn_scores", layer))
        points.append(Address("attn_probs", layer))
        points.append(Address("attn_out", layer))
        points.append(Address("resid_pre", layer))
        points.append(Address("resid_mid", layer))
        points.append(Address("resid_post", layer))
        points.append(Address("mlp_out", layer))
        points.append(Address("value", layer))

    cache = capture(model, tokens, points)

    return {
        "cache": cache,
        "position": pos,
        "tokens": tok_list,
        "word": target_word,
        "text": text,
    }


def compare_senses(model, tokenizer, word, sentences_a, sentences_b, label_a="Sense A", label_b="Sense B"):
    """
    Compare two senses of a word using interp-engine hooks.
    Reports QK (attn_scores), OV (attn_out), residual stream, and MLP per layer.
    """
    print(f"\n{'='*70}")
    print(f"WORD: '{word}'  |  {label_a} vs {label_b}")
    print(f"{'='*70}")

    results_a = []
    results_b = []

    for s in sentences_a:
        r = capture_all_layers(model, tokenizer, s, word)
        if r:
            results_a.append(r)

    for s in sentences_b:
        r = capture_all_layers(model, tokenizer, s, word)
        if r:
            results_b.append(r)

    if not results_a or not results_b:
        print("  Insufficient data for comparison")
        return None

    print(f"\n  {label_a}: {len(results_a)} sentences")
    print(f"  {label_b}: {len(results_b)} sentences")

    # Per-layer comparison
    print(f"\n  {'Layer':>5}  {'QK gap':>10}  {'OV gap':>10}  {'Resid gap':>10}  {'MLP gap':>10}")
    print(f"  {'-'*5}  {'-'*10}  {'-'*10}  {'-'*10}  {'-'*10}")

    layer_data = []
    for layer in range(12):
        # Collect vectors at target position for each sense
        qk_a, qk_b = [], []
        ov_a, ov_b = [], []
        resid_a, resid_b = [], []
        mlp_a, mlp_b = [], []

        for r in results_a:
            pos = r["position"]
            # attn_scores: [batch, heads, query, key] pre-softmax with causal mask (-3.4e38)
            # Use attn_probs instead (post-softmax, no mask artifacts)
            probs = r["cache"]["attn_probs", layer][0, :, :, pos]  # [heads, query, key=pos]
            # Mean attention received by target from all query positions, across heads
            qk_a.append(probs.mean().item())
            ov_a.append(r["cache"]["attn_out", layer][0, pos])
            resid_a.append(r["cache"]["resid_post", layer][0, pos])
            mlp_a.append(r["cache"]["mlp_out", layer][0, pos])

        for r in results_b:
            pos = r["position"]
            probs = r["cache"]["attn_probs", layer][0, :, :, pos]
            qk_b.append(probs.mean().item())
            ov_b.append(r["cache"]["attn_out", layer][0, pos])
            resid_b.append(r["cache"]["resid_post", layer][0, pos])
            mlp_b.append(r["cache"]["mlp_out", layer][0, pos])

        # QK gap: mean difference in attention score magnitude
        qk_gap = abs(np.mean(qk_a) - np.mean(qk_b))

        # OV gap: mean pairwise distance between sense vectors
        ov_gaps = []
        for va in ov_a:
            for vb in ov_b:
                ov_gaps.append(torch.norm(va - vb).item())
        ov_gap = np.mean(ov_gaps) if ov_gaps else 0

        # Same-sense OV baseline
        ov_same = []
        for i, va in enumerate(ov_a):
            for j, vb in enumerate(ov_a):
                if i < j:
                    ov_same.append(torch.norm(va - vb).item())
        for i, va in enumerate(ov_b):
            for j, vb in enumerate(ov_b):
                if i < j:
                    ov_same.append(torch.norm(va - vb).item())
        ov_same_mean = np.mean(ov_same) if ov_same else 0.001

        # Residual stream gap
        resid_gaps = []
        for va in resid_a:
            for vb in resid_b:
                resid_gaps.append(torch.norm(va - vb).item())
        resid_gap = np.mean(resid_gaps) if resid_gaps else 0

        # MLP gap
        mlp_gaps = []
        for va in mlp_a:
            for vb in mlp_b:
                mlp_gaps.append(torch.norm(va - vb).item())
        mlp_gap = np.mean(mlp_gaps) if mlp_gaps else 0

        ov_ratio = ov_gap / ov_same_mean if ov_same_mean > 0 else 0

        layer_data.append({
            "layer": layer,
            "qk_gap": qk_gap,
            "ov_gap": ov_gap,
            "ov_ratio": ov_ratio,
            "resid_gap": resid_gap,
            "mlp_gap": mlp_gap,
        })

        print(f"  {layer:5d}  {qk_gap:10.4f}  {ov_ratio:9.2f}x  {resid_gap:10.4f}  {mlp_gap:10.4f}")

    return layer_data


def run_bridge_validation(model, tokenizer):
    """
    Run bridge with the same 6+6 sentences from bridge_deep.py
    to cross-validate against our hand-built probe.
    """
    reach_sentences = [
        "The bridge over the river was old",
        "They crossed the bridge at sunset",
        "A stone bridge connected the two banks",
        "The old bridge had wooden planks",
        "We stood on the bridge watching boats",
        "The narrow bridge swayed in the wind",
    ]
    wait_sentences = [
        "She will bridge the gap between them",
        "They tried to bridge their differences",
        "Education can bridge the divide in society",
        "His speech helped bridge the disagreement",
        "Music can bridge cultural barriers easily",
        "We must bridge the gap in understanding",
    ]

    return compare_senses(
        model, tokenizer, "bridge",
        reach_sentences, wait_sentences,
        label_a="Noun (structure)", label_b="Verb (connect)"
    )


def run_position_controlled(model, tokenizer):
    """
    Position-controlled sentences for before-cue and after-cue words.
    Validates Lyra's word-order prediction.
    """
    print(f"\n{'='*70}")
    print(f"POSITION-CONTROLLED: Before-cue vs After-cue")
    print(f"{'='*70}")

    # Before-cue: disambiguating words come BEFORE target
    # Expect: OV sense gap (the word knows what it means)
    before_cue = {
        "light": {
            "sense_a": [
                "The light filled every corner softly",
                "Bright light streamed through the glass",
                "Morning light caught the dust floating",
            ],
            "sense_b": [
                "She felt light after the long walk",
                "The light feeling lasted all afternoon",
                "Feeling light she danced down stairs",
            ],
        }
    }

    # After-cue: disambiguating words come AFTER target
    # Expect: QK gap but NOT OV gap (later tokens look back)
    after_cue = {
        "sharp": {
            "sense_a": [
                "The sharp blade cut through paper",
                "A sharp knife sat on the counter",
                "That sharp edge could hurt someone",
            ],
            "sense_b": [
                "The sharp student answered every question",
                "A sharp mind sees patterns in chaos",
                "Her sharp wit impressed the audience",
            ],
        }
    }

    results = {}
    for word, senses in before_cue.items():
        r = compare_senses(
            model, tokenizer, word,
            senses["sense_a"], senses["sense_b"],
            label_a="Before-cue A", label_b="Before-cue B"
        )
        results[f"{word}_before"] = r

    for word, senses in after_cue.items():
        r = compare_senses(
            model, tokenizer, word,
            senses["sense_a"], senses["sense_b"],
            label_a="After-cue A", label_b="After-cue B"
        )
        results[f"{word}_after"] = r

    return results


def run_mlp_exploration(model, tokenizer):
    """
    NEW: Measure MLP contributions to sense disambiguation.
    Our probe never touched this path. interp-engine gives it to us for free.
    """
    print(f"\n{'='*70}")
    print(f"NEW MEASUREMENT: MLP Path Contribution")
    print(f"{'='*70}")

    # Use bridge as our best-characterized word
    reach = [
        "The bridge over the river was old",
        "They crossed the bridge at sunset",
        "A stone bridge connected the two banks",
    ]
    wait = [
        "She will bridge the gap between them",
        "They tried to bridge their differences",
        "Education can bridge the divide in society",
    ]

    results = compare_senses(
        model, tokenizer, "bridge",
        reach, wait,
        label_a="Noun (structure)", label_b="Verb (connect)"
    )

    if results:
        print(f"\n  MLP contribution summary:")
        mlp_peaks = sorted(results, key=lambda x: x["mlp_gap"], reverse=True)[:3]
        for d in mlp_peaks:
            print(f"    Layer {d['layer']}: MLP gap = {d['mlp_gap']:.4f}")

    return results


if __name__ == "__main__":
    model, tokenizer = load_gpt2()

    print("\n" + "#" * 70)
    print("# VALIDATION: interp-engine vs hand-built probe")
    print("#" * 70)

    # 1. Bridge deep validation
    bridge_data = run_bridge_validation(model, tokenizer)

    # 2. Position-controlled (Lyra prediction)
    position_data = run_position_controlled(model, tokenizer)

    # 3. NEW: MLP path exploration
    mlp_data = run_mlp_exploration(model, tokenizer)

    print(f"\n{'='*70}")
    print(f"VALIDATION COMPLETE")
    print(f"{'='*70}")
    print(f"Tool: interp-engine v1.16.0 (eager backend, CPU)")
    print(f"Model: GPT-2 (12 layers, 12 heads)")
    print(f"Hook points used: attn_scores, attn_probs, attn_out, resid_pre,")
    print(f"                  resid_mid, resid_post, mlp_out, value")
    print(f"\nCompare these numbers against bridge_deep.py and")
    print(f"position_controlled.py results from the hand-built probe.")
    print(f"If they match, we can scale using interp-engine infrastructure.")
