"""
Build Word Bank from SemCor
Scans all 37,176 SemCor sentences for polysemous words that:
- Have 2+ distinct senses attested in the corpus
- Have 3+ sentences per sense
- Tokenize as a single token in GPT-2

Saves results to word_bank.json. Run once, use forever.

Requirements (pip install):
  nltk transformers

First run downloads SemCor and WordNet (~30MB):
  import nltk
  nltk.download('semcor')
  nltk.download('wordnet')
  nltk.download('omw-1.4')
"""

import json
import os
import sys
from collections import defaultdict

# Handle proxy environments
os.environ.setdefault('NLTK_ALLOW_PROXIED_URLOPEN', '1')

import nltk
nltk.download('semcor', quiet=True)
nltk.download('wordnet', quiet=True)
nltk.download('omw-1.4', quiet=True)

from nltk.corpus import semcor, wordnet as wn
from transformers import AutoTokenizer


def build_word_bank(output_path="word_bank.json"):
    print("Loading GPT-2 tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained('gpt2')

    print(f"Scanning {len(semcor.sents())} SemCor sentences...")

    # Collect: word -> sense_key -> [sentences]
    word_senses = defaultdict(lambda: defaultdict(list))

    tagged_sents = semcor.tagged_sents(tag='sem')
    total = len(tagged_sents)

    for i, tagged_sent in enumerate(tagged_sents):
        if i % 5000 == 0:
            print(f"  {i}/{total} sentences scanned...")

        sentence = ' '.join(semcor.sents()[i])

        for chunk in tagged_sent:
            if hasattr(chunk, 'label') and chunk.label():
                lemma = chunk.label()
                if isinstance(lemma, str) and '.' in lemma:
                    try:
                        synset = wn.synset(lemma)
                        word = synset.lemmas()[0].name().lower()
                        word_senses[word][lemma].append({
                            "sentence": sentence,
                            "sent_idx": i,
                            "synset": lemma,
                            "definition": synset.definition(),
                        })
                    except Exception:
                        pass

    print(f"  {total}/{total} sentences scanned.")
    print(f"  {len(word_senses)} unique words found.")

    # Filter
    candidates = []
    for word, senses in word_senses.items():
        if len(senses) < 2:
            continue

        # Check GPT-2 tokenization
        tokens = tokenizer.encode(' ' + word)
        if len(tokens) != 1:
            continue

        # Require 3+ sentences per sense, at least 2 such senses
        good_senses = {}
        for sense_key, sent_list in senses.items():
            if len(sent_list) >= 3:
                good_senses[sense_key] = sent_list

        if len(good_senses) < 2:
            continue

        total_sents = sum(len(s) for s in good_senses.values())
        all_synsets = wn.synsets(word)

        # Classify: homonym if senses are from different POS or
        # very different meanings; polyseme if related
        pos_set = set()
        for sk in good_senses:
            try:
                ss = wn.synset(sk)
                pos_set.add(ss.pos())
            except:
                pass

        sense_type = "homonym" if len(pos_set) > 1 else "polyseme"

        candidates.append({
            "word": word,
            "n_attested_senses": len(good_senses),
            "n_wordnet_senses": len(all_synsets),
            "total_sentences": total_sents,
            "sense_type": sense_type,
            "pos_tags": sorted(pos_set),
            "senses": {
                sk: {
                    "definition": sl[0]["definition"],
                    "n_sentences": len(sl),
                    "sentences": [s["sentence"] for s in sl],
                }
                for sk, sl in good_senses.items()
            },
        })

    # Sort by total sentences (most data first)
    candidates.sort(key=lambda x: (-x["n_attested_senses"], -x["total_sentences"]))

    # Save
    output = {
        "metadata": {
            "source": "SemCor (NLTK)",
            "total_semcor_sentences": total,
            "tokenizer": "gpt2",
            "filter": "2+ attested senses, 3+ sentences each, single GPT-2 token",
        },
        "total_candidates": len(candidates),
        "words": candidates,
    }

    with open(output_path, 'w') as f:
        json.dump(output, f, indent=2)

    print(f"\nWord bank saved to {output_path}")
    print(f"Total qualifying words: {len(candidates)}")

    # Summary
    homonyms = sum(1 for c in candidates if c["sense_type"] == "homonym")
    polysemes = sum(1 for c in candidates if c["sense_type"] == "polyseme")
    print(f"  Homonyms (multi-POS): {homonyms}")
    print(f"  Polysemes (same POS): {polysemes}")

    # Top 20
    print(f"\nTop 20 by sense count:")
    for c in candidates[:20]:
        senses_preview = ', '.join(
            f"{sk.split('.')[0]}.{sk.split('.')[1]}({v['n_sentences']})"
            for sk, v in list(c["senses"].items())[:3]
        )
        print(f"  {c['word']:15s}  type={c['sense_type']:10s}  "
              f"senses={c['n_attested_senses']:2d}  sents={c['total_sentences']:4d}  "
              f"[{senses_preview}]")

    return candidates


if __name__ == "__main__":
    output = os.path.join(os.path.dirname(__file__), "word_bank.json")
    build_word_bank(output)
