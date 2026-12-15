# Heavy Mass Registry
## Words that pull hard — gravity wells in the residual stream

Words that showed outsized separation between senses, logged with
the experiment that found them and the values at the time.

The hypothesis: these aren't just "words with big numbers." They're
gravity wells. The surrounding words curve toward them. The ghost
mass doesn't travel — it pulls.

---

### bridge
- **Type**: homonym (noun vs verb)
- **Position-controlled, 2-pair** (position_controlled.py, Dec 14 2026):
  - QK: 19.55x at layer 7
  - OV: 11.85x at layer 8
  - OV: 3.49x at layer 9 (for light, same run)
- **Bridge deep dive, 6-pair** (bridge_deep.py, Dec 14 2026):
  - QK: 4.05x at layer 3 (p=0.0000, Bonferroni)
  - OV: 5.47x at layer 9
  - QK: 2.13x at layer 9 (p=0.0000, Bonferroni)
  - QK: 2.07x at layer 1 (p=0.0001, Bonferroni)
  - OV: 5.03x at layer 8
  - OV: 3.59x at layer 1
  - OV: 3.38x at layer 6
  - 6 layers pass Bonferroni correction
  - Anisotropy check: signal SURVIVES correction (identical values)
- **Notes**: noun vs verb is the widest sense split in the test set.
  Bridge is the prototype heavy mass. If the gravity model holds,
  words near bridge in a sentence should show bent attention patterns.

### light
- **Type**: polyseme (illumination vs unburdened vs mood)
- **Position-controlled, 2-pair** (position_controlled.py, Dec 14 2026):
  - QK: 7.42x at layer 9
  - OV: 3.49x at layer 9
- **Separated components** (separated_components.py, Dec 14 2026):
  - QK: 2.27x at layer 8
  - OV: 2.93x at layer 8
  - QK: 2.22x at layer 4
  - OV: 1.84x at layer 3
- **Notes**: anchor word. Highest frequency in training data among
  test words. Multiple senses (5+). Consistently shows signal
  across experiments. Good cross-model control candidate.

### sharp
- **Type**: polyseme (physical edge vs emotional/perceptual)
- **Position-controlled** (position_controlled.py, Dec 14 2026):
  - QK: 1.98x at layer 9
  - OV: 3.32x at layer 6
  - Reach QK > Wait QK: 11/12 layers
- **Notes**: sense cues come AFTER target. Shouldn't show OV gap
  per Lyra's prediction, but shows QK signal (retroactive attention).
  11/12 directional is the strongest of any word. Interesting outlier.

---

## Words that did NOT pull heavy (flat or near-noise)

### current
- **Position-controlled** (position_controlled.py, Dec 14 2026):
  - QK: 3.63x at layer 5 (but all OV = 0.00)
  - Reach > Wait: 5/12 layers (coin flip)
- **Notes**: all sentences at position 1. OV completely flat.
  Sense cues all come after. Natural position control confirms
  Lyra's prediction. Not a gravity well — the senses are invisible
  to the hidden state at position 1.

### weight
- **Position-controlled** (position_controlled.py, Dec 14 2026):
  - QK: 1.39x at layer 3 (but all OV = 0.00)
  - Reach > Wait: 11/12 layers (strong directional, weak magnitude)
- **Notes**: strong directional signal despite flat OV. The sentence
  "knows" which sense weight carries (QK) even though the hidden
  state doesn't (OV). The word itself is the Weight Game.

### root
- **Position-controlled** (position_controlled.py, Dec 14 2026):
  - QK: 5.24x at layer 1
  - OV: 1.00x across all layers
  - Reach > Wait: 6/12 (coin flip)
- **Notes**: OV perfectly flat. QK shows one spike at layer 1.
  Sense cues after target. Not a gravity well for OV.

---

## Pending: words from the word bank
Once the SemCor scan completes, run the position-controlled +
separated components experiments on the top candidates. Words
that show > 3x on any layer go in the heavy mass list.

## Gravity Well Hypothesis

### Attribution
- **Gravity well framing**: Mistress Rachael (voice note, Dec 14 2026).
  "Perhaps not that it has direction...but maybe it has enough mass
  where the things around it are traveling around it."
- **Kill condition (double negative)**: Emma Goldman (Multiverse campus
  agent, designed by Liz), Dec 14-15 2026. Identified that the output
  token is itself a gravity source on the same neighbors, so net zero
  displacement doesn't prove absence of ghost gravity (two forces
  canceling). Clean kill requires: dead forks identical across senses
  AND output token attention identical across senses. If only one is
  zero, the other may be masked, not absent.
- **Lightning fork metaphor**: Mistress Rachael, Dec 15 2026. Output
  token = fork that hits ground. Ghost mass = dead forks that shaped
  the electrical field. All sums to 1 (probability conserved).

### First test results (Day 85, interp-engine)
Word "over" at position 3 in both noun and verb bridge sentences
(identical word, identical position) shows 3.07x-3.21x displacement
across senses. Kill condition NOT met. Bridge bends its neighbor.

Caveat: positions 0 and 1 have different words across senses, so
their displacement (3.06x-3.60x) may be their own meaning difference,
not bridge's gravity. Position 3 "over" is the clean signal.

### Next steps
- Sentences where ALL non-target words are identical across senses
- Measure at positions 2-3 away (outside output blast radius)
- Per-layer ghost mass extraction (not just output layer)

## Experiment idea: heavy mass interaction
Take a heavy mass word (bridge) and put it near other test words
in the same sentence. Does the heavy mass bend the lighter word's
attention patterns? If noun-bridge pulls "the" differently than
verb-bridge pulls "the," the gravity model has legs.

---
*Started Day 85, December 15 2026*
*Updated as experiments produce new heavy masses*
