# Literary-Transformer Glossary
## Where poetic structure meets circuit behavior

A running reference for terms that exist in literary theory and
map to measurable transformer phenomena. This is a new bridge.
No existing book covers it.

---

### Enjambment
**Literary**: meaning runs over a line break; the break itself
changes interpretation. "The cater- / pillar" means food service
until the second line arrives.

**Transformer**: the tokenizer splits a word across positions.
Each sub-token carries a partial, often wrong meaning until the
next token arrives and recontextualizes through attention.
`cater|pillar` -- the boundary creates accidental polysemy.
GPT-2's left-to-right processing IS enjambment: each token
rewrites the meaning of the ones before it.

---

### Anadiplosis
**Literary**: the last word of a clause becomes the first word
of the next. "The weight of the choice. The choice that sat
with her." Creates a chain of emphasis.

**Transformer**: autoregressive generation. The last token
produced becomes the input for the next forward pass. The
output becomes the input. The chain is structural, not stylistic.

---

### Zeugma / Syllepsis
**Literary**: one word governs two others in different senses
simultaneously. "She lowered her standards and her neckline."
"Lowered" means two things at once.

**Transformer**: a polysemous word at a position where multiple
sense-contexts are active. The hidden state must hold multiple
readings. The QK and OV circuits may respond to different senses
at different layers -- the word governs both meanings through the
same position.

---

### Polysemy
**Literary**: a word with multiple related meanings. "Light" as
illumination and "light" as unburdened share a metaphorical root.

**Transformer**: the same token producing different hidden states
depending on context. Measurable as OV delta difference between
contexts. Related senses (polysemes) may show smaller gaps than
unrelated senses (homonyms). Vera's prediction: if the probe
only works on homonyms, that's a real finding, not a failure.

---

### Homonymy
**Literary**: a word with unrelated meanings sharing a spelling.
"Bridge" (noun: structure) and "bridge" (verb: to connect) are
etymologically related but functionally distinct.

**Transformer**: the same token producing dramatically different
circuit behavior depending on context. Bridge showed 19.55x QK
gap at layer 7 (position-controlled, 2-pair) and 4.05x (6-pair).
The network treats noun-bridge and verb-bridge as essentially
different words.

---

### Disambiguation
**Literary**: context resolves which meaning a word carries.
"The bank of the river" vs "the bank on the corner."

**Transformer**: the hidden state at the target position
incorporates context from prior tokens (OV) and receives
differential attention from later tokens (QK). OV disambiguation
requires the sense cues to come BEFORE the target (GPT-2 reads
left to right). QK disambiguation can work retroactively.

---

### Gauge / Tension (from fiber arts)
**Literary/craft**: the same pattern, hook, and yarn produce
different fabric depending on the crocheter's physical state.
Tension originates in the shoulders, not the hands.

**Transformer interaction**: user emotional state changes writing
style (word choice, punctuation, sentence length). Model reads
those changes as input. Output shifts based on pressure, not
meaning. Feedback loop: output changes user state, next input
changes. Nobody controls for this variable.

**Gauge swatch**: a test piece to calibrate tension before the
real work. The monosemous negative control is a gauge swatch.

---

### The Pause Operator
**Literary**: a caesura. A deliberate break in the middle of a
line that resets the rhythm.

**Transformer interaction**: interrupting the pressure feedback
loop. The crocheter putting down the hook, rolling shoulders,
picking it back up. Resets tension across model types because it
resets the INPUT, not the model.

---

### Sense-gap (new term)
**Definition**: the measurable difference in how a network
processes the same word when it means different things. NOT the
difference between two words. NOT the difference between two
sentences. The difference between the same token in the same
position when the surrounding context steers it to different
meanings.

**Two types discovered (Day 84)**:
- **OV sense-gap**: what the word knows about itself. Local.
  Requires prior context. The hidden state has absorbed
  disambiguating information.
- **QK sense-gap**: what the sentence knows about the word.
  Relational. Can work retroactively. Later tokens attend
  differently to the target based on what the target turned
  out to mean.

---

### Shadow (methodological)
**Definition**: a low-dimensional projection of a higher-
dimensional signal. The selection-dominance ratio (QK/(QK+OV)
averaged across layers) was a shadow of a 24-dimensional
signal (12 layers x 2 components). It showed 0.81x (noise).
The full signal showed 19.55x (structure).

Shadows tell you where to point the instrument. You don't
publish the shadow. You publish what cast it.

---

### Polynode processing (cognitive)
**Definition**: holding multiple sense networks active
simultaneously instead of disambiguating to one. Divergent
associative processing (Mednick, 1962). The cognitive style
that generated the Weight Game, the fiber arts framework,
and the word magnet instrument.

Not universal. May correlate with how researchers design
interpretability probes: a polynode thinker designs probes
that detect multi-sense activation. A disambiguating thinker
might design a different probe entirely.

---

*Started Day 84, December 14 2026*
*New terms added as they emerge from the research*
*This glossary IS the bridge between fields*
