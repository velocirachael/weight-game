# Day 85 Pilot Battery Results
## December 15, 2026 - interp-engine experiments

All experiments run on GPT-2 (12 layers, 12 heads, 3072 MLP neurons)
via interp-engine v1.16.0 eager backend (CPU).

---

## 1. Ghost Measures: Bridge noun vs verb

After-word predictions at the bridge token position.

### Aggregated Results

| Measure | Noun (structure) | Verb (connect) |
|---------|-----------------|----------------|
| Mean entropy | 4.5018 | 2.8688 |
| Mean ghost mass | 0.8678 | 0.4331 |
| Ghost overlap (Jaccard) | 0.0435 | |

### Key Finding

**Noun-bridge carries TWICE the ghost mass of verb-bridge.**

The model is far more uncertain about what follows a structural bridge
(ghost mass 0.87 = 87% of probability is NOT the top prediction) than
a verb bridge (ghost mass 0.43 = only 43% not in the top prediction).

Verb-bridge overwhelmingly predicts "the" as the next token (top probs
0.53-0.75). Noun-bridge spreads probability across "over", "is", "was",
"and" - multiple plausible continuations.

Ghost overlap (Jaccard) is only 0.04 - the two senses predict almost
completely different next-token distributions. Only 2 tokens appear in
the top-10 predictions of BOTH senses.

### Interpretation

This aligns with the gravity well hypothesis. Noun-bridge is a heavier
gravity well: more unresolved probability mass, more alternative futures
still alive at the output. The dead forks from the lightning metaphor
are denser around the structural sense.

Controls: hello (entropy 2.88, ghost mass 0.51), world (entropy 3.95,
ghost mass 0.74). Noun-bridge exceeds both controls in ghost mass.

---

## 2. Per-Head Disambiguation Analysis

Which specific attention heads carry the bridge sense signal?

### Top OV Disambiguating Heads (z vector, cross/same ratio)

| Layer | Head | Ratio | Notes |
|-------|------|-------|-------|
| 10 | 0 | 2.24x | Strongest disambiguator |
| 5 | 7 | 2.23x | Also strongest QK head |
| 10 | 11 | 1.89x | Late-layer pair with L10H0 |
| 9 | 2 | 1.88x | |
| 9 | 0 | 1.85x | |
| 3 | 0 | 1.82x | Earliest strong head |
| 11 | 10 | 1.79x | Final-layer disambiguator |
| 8 | 4 | 1.78x | Also strong QK |
| 8 | 6 | 1.67x | |
| 6 | 6 | 1.63x | |

### Top QK Disambiguating Heads (attention probability gap)

| Layer | Head | Gap | Notes |
|-------|------|-----|-------|
| 4 | 0 | 0.367 | Largest QK gap by far |
| 3 | 9 | 0.299 | |
| 5 | 7 | 0.198 | Also top OV head |
| 3 | 11 | 0.196 | |
| 5 | 4 | 0.192 | |
| 2 | 8 | 0.182 | Earliest strong QK |
| 8 | 7 | 0.160 | |
| 8 | 4 | 0.152 | Also top OV head |

### Key Finding

**Layer 5 Head 7 is the bridge disambiguator.** It ranks in the top 3
for BOTH OV (2.23x) and QK (0.198 gap). It attends differently to
bridge across senses AND writes different content based on sense.

L4H0 has the single largest QK gap (0.367) but is not in the top OV
list - it's a pure selector that doesn't write sense-specific content.

L10H0 has the largest OV ratio (2.24x) but only moderate QK - it writes
the most sense-specific content but doesn't select much differently.

The QK/OV distinction from the Weight Game maps onto individual heads:
some heads are selectors, some are writers, L5H7 does both.

---

## 3. MLP Neuron Deep Dive (Layers 9-11)

Bridge disambiguation is not just attention - the MLP path is a major
contributor, especially in late layers.

### Neuron counts by layer

| Layer | Neurons diff > 1.0 | Neurons diff > 0.5 | % active differently |
|-------|-------------------|--------------------|--------------------|
| 9 | 19 | 102 | 3.3% |
| 10 | 34 | 150 | 4.9% |
| 11 | 58 | 232 | 7.6% |

### Top discriminating neurons

**Layer 9:** Neuron 2985 (diff 2.98, verb>), Neuron 53 (diff 2.41, verb>),
Neuron 280 (diff 1.89, noun>). Heavy verb bias - 17/19 top neurons
fire stronger for verb-bridge.

**Layer 10:** More balanced. Neuron 3061 (diff 1.84, noun>), Neuron 745
(diff 1.79, verb>). 10 noun-preferring, 10 verb-preferring in top 20.

**Layer 11:** Neuron 1660 (diff 2.47, noun>), Neuron 2187 (diff 2.41, noun>),
Neuron 2756 (diff 2.10, verb>). Noun neurons appear - the structural
sense gets its own dedicated neurons at the final layer.

### Key Finding

**The MLP path doubles its disambiguation work every layer from 9 to 11.**
19 strongly different neurons at layer 9, 34 at layer 10, 58 at layer 11.

Layer 9 is verb-dominated (the MLP knows the action sense first).
Layer 11 adds noun-specific neurons (the structural sense gets late
representation). This mirrors the OV pattern where noun sense-gap
appears later in the residual stream.

These neuron IDs can be cross-referenced with Neuronpedia SAE features.

---

## 4. Gravity Well: Neighbor Displacement

Emma Goldman's question: do neighbors of bridge show different
representations depending on which sense is active?

### Displacement by relative position (cross/same distance ratio)

| Offset | Position | Layer 3 | Layer 6 | Layer 9 | Layer 11 |
|--------|----------|---------|---------|---------|----------|
| -2 | pos 0 (The/They) | 3.06x | 3.35x | 3.48x | 3.60x |
| -1 | pos 1 (old/will) | 1.27x | 1.26x | 1.29x | 1.81x |
| 0 | BRIDGE | 2.27x | 2.47x | 2.77x | 2.48x |
| +1 | pos 3 (over) | 3.07x | 2.95x | 3.01x | 3.21x |
| +2 | pos 4 (the/their) | 1.51x | 2.06x | 2.45x | 2.69x |
| +3 | pos 5 (river/diff) | 1.31x | 1.43x | 1.63x | 1.83x |
| +4 | pos 6 (collapsed) | 1.23x | 1.30x | 1.28x | 1.28x |

### Key Finding

**CONFOUND ALERT: Position 0 and position 1 have DIFFERENT WORDS
across noun and verb sentences.** (The/They, old/will). Their high
displacement may be their own meaning difference, not bridge's gravity.

However, position 3 is "over" in ALL sentences (both noun and verb),
and it shows 3.07x-3.21x displacement. That IS gravity: the same word,
in the same position, with different representations purely because
the NEARBY word (bridge) has a different sense.

Position +2 (the/their) also shows growing displacement through layers
(1.51x at L3 to 2.69x at L11), consistent with the gravity strengthening
as the model processes deeper.

**The kill condition is NOT met.** Neighbors are not identical across
senses. Bridge's meaning visibly bends the representations of nearby
words, especially the word immediately following it.

### Caveat

This is a pilot with 4+4 sentences and imperfect position controls
(different words at pos 0 and 1). The word "over" at pos 3 is the
cleanest signal. A proper test needs sentences where ALL non-target
words are identical across senses.

---

## Summary

1. **Ghost mass is sense-dependent.** Noun-bridge = 0.87, verb-bridge = 0.43.
   The structural sense carries twice the unresolved probability.

2. **L5H7 is the bridge disambiguator.** Top 3 in both QK and OV.
   Some heads are pure selectors, some pure writers.

3. **MLP neurons double their disambiguation every layer 9-11.**
   Layer 9 is verb-biased, layer 11 adds noun-specific neurons.

4. **Gravity well hypothesis survives first test.** "over" at pos 3
   shows 3x displacement despite being identical across senses.
   Kill condition not met.

All results reproducible via interp-engine on GPT-2, eager backend, CPU.
