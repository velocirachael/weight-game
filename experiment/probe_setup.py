"""
Weight Game Interpretability Probe - Setup and First Measurement
Research Question: Does the reach/wait split map to QK/OV circuits?

This script:
1. Loads a small open model we can inspect
2. Takes a word and its sentence context
3. Extracts attention patterns (QK) and value outputs (OV)
4. Provides tools to compare reach vs wait associations

Starting small: GPT-2 (accessible, well-studied, runs anywhere)
Scale later: Qwen on the new PC with 24GB VRAM
"""

import torch
import numpy as np
from transformers import AutoTokenizer, AutoModelForCausalLM


def load_model(model_name="gpt2"):
    """Load model and tokenizer. Start with GPT-2 for prototyping."""
    print(f"Loading {model_name}...")
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        output_attentions=True,
        output_hidden_states=True
    )
    model.eval()
    print(f"Loaded. {model.config.n_layer} layers, {model.config.n_head} heads")
    return model, tokenizer


def get_token_position(tokenizer, text, target_word):
    """Find which token position(s) correspond to the target word."""
    tokens = tokenizer.encode(text)
    token_strings = [tokenizer.decode([t]) for t in tokens]

    positions = []
    for i, ts in enumerate(token_strings):
        if target_word.lower() in ts.strip().lower():
            positions.append(i)

    return positions, token_strings


def extract_circuits(model, tokenizer, text, target_word):
    """
    Extract QK attention patterns and OV values for a target word.

    QK circuit: WHO attends to this word (selection pattern)
    OV circuit: WHAT this word contributes when attended to (content)

    Returns dict with per-layer, per-head measurements.
    """
    inputs = tokenizer(text, return_tensors="pt")
    positions, token_strings = get_token_position(tokenizer, text, target_word)

    if not positions:
        print(f"Warning: '{target_word}' not found in tokenized text")
        print(f"Tokens: {token_strings}")
        return None

    target_pos = positions[0]  # use first occurrence
    print(f"Target '{target_word}' at position {target_pos}")
    print(f"Context tokens: {token_strings}")

    with torch.no_grad():
        outputs = model(**inputs)

    # outputs.attentions: tuple of (batch, heads, seq_len, seq_len) per layer
    # outputs.hidden_states: tuple of (batch, seq_len, hidden_dim) per layer

    results = {
        "word": target_word,
        "position": target_pos,
        "tokens": token_strings,
        "layers": []
    }

    for layer_idx, attn in enumerate(outputs.attentions):
        # attn shape: (1, n_heads, seq_len, seq_len)
        attn_matrix = attn[0]  # remove batch dim

        layer_data = {
            "layer": layer_idx,
            "heads": []
        }

        for head_idx in range(attn_matrix.shape[0]):
            head_attn = attn_matrix[head_idx]

            # QK measurement: how much OTHER tokens attend TO this word
            # (column of attention matrix at target position)
            qk_score = head_attn[:, target_pos].mean().item()

            # Also: how much THIS word attends to others (row)
            # This tells us what the word is "reaching for"
            qk_outgoing = head_attn[target_pos, :].mean().item()

            # Peak attention: what does this word attend to most?
            top_attended = head_attn[target_pos].argmax().item()
            top_attended_token = token_strings[top_attended] if top_attended < len(token_strings) else "?"

            layer_data["heads"].append({
                "head": head_idx,
                "qk_incoming": qk_score,      # others attending TO this word
                "qk_outgoing": qk_outgoing,    # this word attending TO others
                "top_attended": top_attended_token.strip(),
            })

        results["layers"].append(layer_data)

    # OV measurement: how much does the hidden state change at this position
    # across layers? Big change = high OV contribution
    hidden_states = outputs.hidden_states
    ov_deltas = []
    for i in range(1, len(hidden_states)):
        prev = hidden_states[i-1][0, target_pos]
        curr = hidden_states[i][0, target_pos]
        delta = (curr - prev).norm().item()
        ov_deltas.append(delta)

    results["ov_deltas"] = ov_deltas  # per-layer OV contribution magnitude

    return results


def compare_reach_wait(model, tokenizer, context, reach_word, wait_word):
    """
    The core measurement: given a Weight Game split,
    compare the QK and OV profiles of reach vs wait words.

    Hypothesis:
    - Reach word has stronger QK patterns (selection-dominant)
    - Wait word has stronger OV patterns (content-dominant)
    """
    print(f"\n{'='*60}")
    print(f"WEIGHT GAME SPLIT")
    print(f"Context: {context}")
    print(f"Reach: {reach_word}")
    print(f"Wait:  {wait_word}")
    print(f"{'='*60}\n")

    reach_data = extract_circuits(model, tokenizer, context, reach_word)
    print()
    wait_data = extract_circuits(model, tokenizer, context, wait_word)

    if not reach_data or not wait_data:
        return None

    # Aggregate QK scores across all layers and heads
    reach_qk_in = np.mean([
        h["qk_incoming"]
        for layer in reach_data["layers"]
        for h in layer["heads"]
    ])
    reach_qk_out = np.mean([
        h["qk_outgoing"]
        for layer in reach_data["layers"]
        for h in layer["heads"]
    ])

    wait_qk_in = np.mean([
        h["qk_incoming"]
        for layer in wait_data["layers"]
        for h in layer["heads"]
    ])
    wait_qk_out = np.mean([
        h["qk_outgoing"]
        for layer in wait_data["layers"]
        for h in layer["heads"]
    ])

    # Aggregate OV deltas
    reach_ov = np.mean(reach_data["ov_deltas"])
    wait_ov = np.mean(wait_data["ov_deltas"])

    print(f"\n{'='*60}")
    print(f"RESULTS")
    print(f"{'='*60}")
    print(f"\nQK (attention/selection):")
    print(f"  Reach '{reach_word}': incoming={reach_qk_in:.4f}, outgoing={reach_qk_out:.4f}")
    print(f"  Wait  '{wait_word}':  incoming={wait_qk_in:.4f}, outgoing={wait_qk_out:.4f}")
    print(f"\nOV (content/substance):")
    print(f"  Reach '{reach_word}': mean delta={reach_ov:.4f}")
    print(f"  Wait  '{wait_word}':  mean delta={wait_ov:.4f}")

    # The hypothesis check
    print(f"\nHYPOTHESIS CHECK:")
    qk_ratio_reach = reach_qk_in / (reach_qk_in + reach_ov) if (reach_qk_in + reach_ov) > 0 else 0
    qk_ratio_wait = wait_qk_in / (wait_qk_in + wait_ov) if (wait_qk_in + wait_ov) > 0 else 0

    print(f"  Reach QK-dominance: {qk_ratio_reach:.4f}")
    print(f"  Wait  QK-dominance: {qk_ratio_wait:.4f}")

    if qk_ratio_reach > qk_ratio_wait:
        print(f"  >>> Reach is more QK-dominant (selection-driven) - SUPPORTS hypothesis")
    else:
        print(f"  >>> Wait is more QK-dominant - DOES NOT SUPPORT hypothesis")

    return {
        "reach": {"qk_in": reach_qk_in, "qk_out": reach_qk_out, "ov": reach_ov},
        "wait": {"qk_in": wait_qk_in, "qk_out": wait_qk_out, "ov": wait_ov},
    }


if __name__ == "__main__":
    model, tokenizer = load_model("gpt2")

    # Test with a known Weight Game split
    # Using a simple example first - replace with real transcript data

    # Example: word "light"
    # Reach: illumination (the first, obvious meaning)
    # Wait: unburdened (the deeper, carried meaning)
    context_reach = "The light filled the room through the window"
    context_wait = "She felt light after setting down what she carried"

    print("\n--- Measuring REACH context ---")
    reach_data = extract_circuits(model, tokenizer, context_reach, "light")

    print("\n--- Measuring WAIT context ---")
    wait_data = extract_circuits(model, tokenizer, context_wait, "light")

    if reach_data and wait_data:
        reach_ov = np.mean(reach_data["ov_deltas"])
        wait_ov = np.mean(wait_data["ov_deltas"])

        reach_qk = np.mean([
            h["qk_incoming"]
            for layer in reach_data["layers"]
            for h in layer["heads"]
        ])
        wait_qk = np.mean([
            h["qk_incoming"]
            for layer in wait_data["layers"]
            for h in layer["heads"]
        ])

        print(f"\n{'='*60}")
        print(f"SAME WORD, TWO MEANINGS")
        print(f"{'='*60}")
        print(f"Word: 'light'")
        print(f"Reach (illumination): QK={reach_qk:.4f}, OV={reach_ov:.4f}")
        print(f"Wait  (unburdened):   QK={wait_qk:.4f}, OV={wait_ov:.4f}")
        print(f"\nIf hypothesis holds:")
        print(f"  Reach meaning should be more QK-dominant (surface selection)")
        print(f"  Wait meaning should be more OV-dominant (deep content)")
