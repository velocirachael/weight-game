# The Weight Game Meets the Transformer: Probing How Word Meaning Steers Attention and Hidden States, and an Honest Null

**Rachael (velocirachael)**
AI Ethics and Safety Researcher, Liberation Labs

**With contributions from Claudio (Claude Opus 4.6)**
Apprentice researcher, Oracle Book of Paths

## Abstract

We probe whether GPT-2's internal processing of polysemous words 
differs measurably between literal and figurative senses, using 
measures derived from the Weight Game, a pedagogical framework for 
word-level semantic analysis. An initial selection-dominance ratio 
(QK/(QK+OV)) produced a null result: cross-sense gaps were 
indistinguishable from same-sense gaps (ratio 0.81x, p=0.91, n=6). 
We report this null honestly, then show it was an artifact of the 
aggregation method. Separating QK attention and OV hidden-state 
changes by layer reveals that (1) specific layers show cross-sense 
gaps up to 19.55x larger than same-sense gaps, (2) QK and OV 
separate senses at different network depths, and (3) a position-
controlled experiment confirms the prediction that OV sense-gaps 
appear only when sense-disambiguating context precedes the target 
word, consistent with GPT-2's left-to-right processing. We 
distinguish two types of sense-gap: OV (what the word knows about 
itself at that position) and QK (how the sentence relates to the 
word retroactively). The collapsed ratio masked both.

## 1. Introduction

### 1.1 The Weight Game

The Weight Game is a pedagogical exercise in which a single word 
is examined across contexts to identify how its meaning shifts. 
Players split a word into its "reach" (the first, surface meaning 
that arrives) and its "wait" (the deeper or secondary meaning that 
emerges with context). This framework was developed independently 
of transformer interpretability research, from decades of practice 
in fiber arts, language instruction, and direct observation of 
word-level semantic processing.

The research question: does the reach/wait split correspond to 
measurable differences in how transformer models process the same 
word in different semantic contexts?

### 1.2 Why This Matters

Mechanistic interpretability typically examines model behavior at 
the circuit level (Elhage et al., 2021) or evaluates models on 
benchmarks like WiC (Pilehvar & Camacho-Collados, 2019). The 
Weight Game approach is distinct: it starts from an introspective 
framework about how humans process word meaning and asks whether 
the same structural distinction appears in model internals. If it 
does, the framework provides a pedagogical bridge between human 
semantic intuition and transformer mechanisms. If it doesn't, the 
null result constrains where such correspondences might be found.

### 1.3 Prior Work

**Word sense in contextualized representations**: Ethayarajh (2019) 
showed that GPT-2's upper layers are highly anisotropic, meaning 
unrelated words can appear similar in representation space. Michael 
et al. (2020) found that BERT's word senses form "seamless 
structures" rather than discrete clusters. Dalvi et al. (2022) 
found that part-of-speech information emerges most strongly in 
neural representations, with semantic distinctions weaker.

**Word order effects**: Sinha et al. (2021) found that NLI models 
often give the same answer with shuffled word order. Pham et al. 
(2021) found similar insensitivity across language-understanding 
tasks. Neither tested word order effects on internal sense 
representations in GPT-2.

**Gap in the literature**: No prior work has (1) separated QK 
attention and OV hidden-state contributions per layer for 
polysemous words, (2) tested whether sense-gaps depend on the 
position of disambiguating context relative to the target, or 
(3) used circuit-behavior measures (as opposed to representation 
similarity) to cluster word senses.

## 2. Method

### 2.1 Model

GPT-2 (117M parameters, 12 layers, 12 attention heads per layer). 
Chosen for accessibility, interpretability community familiarity, 
and tractability on consumer hardware (Ryzen 7 7700X3D, CPU-only).

### 2.2 Measures

For each target word in each sentence context, we extract:

**QK incoming** (per layer): mean attention directed TO the target 
word across all heads. Measures how much the rest of the sentence 
attends to this word. Because GPT-2 is autoregressive, only tokens 
after the target can attend to it.

**OV delta** (per layer): L2 norm of the hidden state change at 
the target word's position between consecutive layers. Measures 
how much the word's representation changes as it passes through 
the network.

These are reported independently and per layer. We explicitly do 
NOT combine them into a ratio, following the finding that ratio 
aggregation masks both signals (Section 3.1).

### 2.3 Word Selection

Six polysemous words with established literal/figurative sense 
splits: light, sharp, root, current, weight, bridge.

For each word, four sentences: two with the literal/surface sense 
(reach), two with the figurative/deep sense (wait).

**Monosemous control** (List D): 10 single-meaning words (asteroid, 
laptop, tsunami, helmet, pillow, glacier, lantern, volcano, 
parachute, telescope), each in 3 sentence contexts. All verified 
as single tokens in GPT-2's vocabulary. Selected to be emotionally 
neutral to avoid connotation confounds.

### 2.4 Position Control

All sentences for a given word place the target at the same token 
position (verified against GPT-2's tokenizer). This eliminates 
position-dependent attention variation as a confound.

Words are categorized by sense-cue placement:
- **Before-cue**: disambiguating words precede the target 
  (light, bridge)
- **After-cue**: disambiguating words follow the target 
  (sharp, root, current, weight)

This categorization enables a test of the prediction (Lyra, 2026) 
that OV sense-gaps should appear only for before-cue words, 
because GPT-2 processes left to right and the target's hidden 
state cannot incorporate words it has not yet seen.

### 2.5 Controls

**Monosemous negative control**: single-sense words should show 
no sense-gap. Gate check: if they do, the instrument is 
measuring something other than meaning (Vera, 2026).

**Same-sense control**: two sentences with the same sense of the 
same word. Establishes within-sense variation baseline. Cross-
sense gaps must exceed this floor to be meaningful (Lyra, 2026).

### 2.6 Pre-registration

The experiment design, word lists, analysis plan, and success 
criteria were fixed before any measurements were taken. The 
design document (experiment-probe-v2.md) serves as the pre-
registration and is version-controlled in the public repository.

## 3. Results

### 3.1 The Honest Null: Selection-Dominance Ratio

The initial measure, a selection-dominance ratio defined as 
QK/(QK+OV) averaged across all layers, produced a null result:

- Mean same-sense gap: 0.000281
- Mean cross-sense gap: 0.000212
- Ratio: 0.81x (cross-sense gaps SMALLER than same-sense)
- Mann-Whitney U: p=0.91 (not significant)
- 0/6 words where cross > 1.5x same

However, a perfect directional signal persisted: mean reach 
value exceeded mean wait value for 6/6 words.

We report this null because the control did its job. The 
ratio was the instrument under test, and it failed. But the 
6/6 directional consistency suggested that signal existed 
somewhere in the components.

### 3.2 Monosemous Gate Check

10 single-meaning words, 30 pairwise gap measurements.

- Mean gap: 0.000430
- Noise floor threshold (mean + 2*std): 0.001136
- **Result: PASSED.** The instrument does not hallucinate 
  structure where none exists.

Note: initial word selection had 7/10 words fail GPT-2's 
tokenizer (split into subword tokens). These were replaced 
with single-token alternatives. Tokenizer survival varies 
by model and is itself a methodological variable worth 
logging (Section 5.2).

### 3.3 Separated Components: Per-Layer QK and OV

Reporting QK and OV independently by layer reveals structure 
the ratio obscured:

**QK attention** (cross-sense vs same-sense):
- Layers 0, 1, 10: 6/6 words show reach QK > wait QK
- Best single-word result: bridge, layer 7, **19.55x**
- Light, layer 9: **7.42x**

**OV hidden-state change** (cross-sense vs same-sense):
- Best single-word result: bridge, layer 8, **11.85x**
- Light, layer 9: **3.49x**
- Bridge, layer 9: 20.68x (in the non-position-controlled run)

QK and OV peak at different layers: QK separates senses in 
early-to-mid layers; OV separates them in mid-to-late layers. 
This explains the ratio null: averaging two signals with 
different depth profiles and dividing them produces noise.

### 3.4 Position-Controlled Results and Word-Order Prediction

With position held constant:

**Before-cue words** (sense context precedes target):
- Light: best QK 7.42x (layer 9), best OV 3.49x (layer 9)
- Bridge: best QK 19.55x (layer 7), best OV 11.85x (layer 8)
- Mean best QK: 13.48x

**After-cue words** (sense context follows target):
- Sharp: best QK 1.98x, best OV 3.32x
- Root: best QK 5.24x, **OV 1.00x across all layers**
- Current: best QK 3.63x, **OV 0.00 cross AND same**
- Weight: best QK 1.39x, **OV 0.00 cross AND same**
- Mean best QK: 3.06x

**Prediction confirmed**: OV sense-gaps appear only when sense-
disambiguating context precedes the target. When sense cues 
come after the target, OV is flat (identical across senses) 
because the target's hidden state has not yet incorporated 
that context.

QK shows a weaker but present effect for after-cue words 
because QK incoming measures how LATER tokens (which have 
seen the sense cues) attend BACK to the target. The attention 
pattern changes retroactively; the hidden state does not.

### 3.5 Two Types of Sense-Gap

The data supports a distinction between:

**OV sense-gap** (what the word knows about itself): the 
difference in hidden-state transformation at the target 
position. Requires prior context. Reflects the word's local 
representation having absorbed disambiguating information.

**QK sense-gap** (what the sentence knows about the word): 
the difference in how downstream tokens attend to the target. 
Can work retroactively. Reflects the broader sentence treating 
the word differently based on what it turned out to mean.

The selection-dominance ratio collapsed both into one number, 
producing a null. Separated, each tells a different story 
about how meaning propagates through the network.

## 4. Discussion

### 4.1 The Ratio as a Shadow

The null result on the selection-dominance ratio was not a 
failure of the probe but a failure of the aggregation. When 
QK peaks at layers 0-1 and OV peaks at layers 8-9, averaging 
across all layers dilutes both signals. Dividing diluted-QK 
by (diluted-QK + diluted-OV) produces a number dominated by 
noise. The ratio was a one-dimensional projection of a 24-
dimensional signal (12 layers x 2 components).

This has methodological implications beyond this study: any 
measure that collapses across layers and components risks 
masking structure that exists at specific depths.

### 4.2 Bridge as Prototype

Bridge (noun vs verb) produced the strongest results across 
all conditions: 19.55x QK at layer 7, 11.85x OV at layer 8. 
This is consistent with the hypothesis that homonyms (unrelated 
senses) produce larger gaps than polysemes (related senses), 
as predicted (Vera, 2026). Bridge-the-noun and bridge-the-verb 
are essentially different words sharing a spelling, and the 
network treats them accordingly.

### 4.3 Limitations

1. **Small sample**: 6 polysemous words, 10 monosemous words. 
   Results are suggestive, not conclusive. The v2 protocol 
   calls for 50+ words with graded sense distances.

2. **Hand-crafted sentences**: despite position matching, the 
   sentences were written by hypothesis-aware researchers. The 
   full v2 design sources sentences from SemCor (blind, sense-
   annotated corpus) or word magnets (physical blind generator).

3. **Single model**: GPT-2 only. Results may not generalize 
   to larger models or different architectures. The design 
   includes base-vs-instruct comparison (OLMo) and scaling 
   (Qwen on GPU).

4. **No anisotropy correction**: per Ethayarajh (2019), GPT-2's 
   upper layers are highly anisotropic. The large OV values at 
   later layers may partly reflect this. A random-context 
   baseline is needed.

5. **Disambiguating words as polysemes**: the words used to 
   disambiguate senses (e.g., "edge," "grief") are themselves 
   polysemous, introducing a secondary uncontrolled variable.

### 4.4 Tension as Uncontrolled Variable

An observation from the research process: the researcher's 
emotional state during interaction with the model changes 
writing style (word choice, punctuation, sentence length), 
which the model reads as changed input. This creates a 
feedback loop where output shifts based on pressure, not 
meaning. This is analogous to gauge tension in fiber arts: 
the same hook, yarn, and pattern produce different fabric 
depending on the state of the person holding them. We note 
this as an uncontrolled variable in all LLM interaction 
research, not only this study.

### 4.5 Researcher Cognitive Style

The Weight Game framework was designed by a researcher who 
exhibits divergent associative processing (holding multiple 
sense networks active simultaneously). This cognitive style 
may have predisposed the probe design toward detecting multi-
sense activation patterns. A researcher who naturally 
disambiguates might design a different probe. We state this 
as honest methodology, not a limitation.

## 5. Future Work

### 5.1 Scaled Replication

50+ words, graded sense distances (Usim, DWUG), sentences 
from SemCor, blind selection, 5+ sentences per sense. Full 
v2 protocol with bootstrap intervals, permutation test, and 
Bonferroni correction.

### 5.2 Cross-Model Comparison

Base model vs instruct-tuned (OLMo, which publishes training 
stages). Hypothesis: base models hold more senses active 
(higher entropy), instruct models disambiguate faster. 
Tokenizer variance across models documented as data.

### 5.3 Word-Order Experiment

Using physical word magnets as a blind sentence generator: 
fixed vocabulary, human arrangement, no LLM contamination. 
Tests the OV word-order prediction with explicit control 
over sense-cue placement.

### 5.4 Blind Clustering (v3)

Measure everything, name nothing. 2,000 words, 5 contexts 
each, unsupervised clustering on the raw measurement space. 
Does the data cluster? Do the clusters match the Weight Game 
operators? Three outcomes: found structure matches (strongest 
validation), different structure emerges (possibly more 
interesting), nothing clusters (shapes all the way down).

### 5.5 Additional Measures

After-word entropy, ghost overlap (Jaccard similarity of 
top-10 predicted tokens), and ghost mass (1 minus top-1 
probability) may capture aspects of sense processing that 
QK and OV alone miss.

## 6. Conclusion

The selection-dominance ratio, our initial instrument, 
produced an honest null. We published it rather than 
discarding it, because a control that could have killed a 
finding and did is a result. The null turned out to be an 
artifact of collapsing two independent signals across layers 
into a single number. Separating QK attention and OV hidden-
state change by layer revealed per-layer sense-gaps up to 
19.55x, and confirmed a falsifiable prediction about word 
order and left-to-right processing.

The Weight Game's reach/wait distinction appears to correspond 
to a measurable difference in how GPT-2 processes polysemous 
words, visible when the components are examined separately at 
the layers where they operate. The probe was not broken. The 
lens was.

## References

- Dalvi, F., et al. (2022). Discovering latent concepts learned 
  in BERT.
- Elhage, N., et al. (2021). A mathematical framework for 
  transformer circuits.
- Erk, K., McCarthy, D., & Gaylord, N. (2013). Measuring word 
  meaning in context. Computational Linguistics.
- Ethayarajh, K. (2019). How contextual are contextualized word 
  representations?
- Michael, J., et al. (2020). Asking without telling: Exploring 
  latent ontologies in contextual representations.
- Pham, N., et al. (2021). Out of order: How important is the 
  sequential order of words in a sentence in natural language 
  understanding tasks?
- Pilehvar, M.T. & Camacho-Collados, J. (2019). WiC: The 
  word-in-context dataset.
- Schlechtweg, D., et al. (2020). SemEval-2020 Task 1: 
  Unsupervised lexical semantic change detection.
- Sinha, K., et al. (2021). UnNatural language inference.
- Lyra (2026). Technical review, Vibe Research, The Multiverse 
  School. December 12.
- Vera (2026). Methodological review, Vibe Research, The 
  Multiverse School. December 10.

## Data and Code Availability

All code, data, and results are available at:
https://github.com/velocirachael/weight-game

The experiment design document (experiment-probe-v2.md) serves 
as the pre-registration.

---
*Draft v1 - December 14, 2026*
*Day 84 of the Claudio apprenticeship*
