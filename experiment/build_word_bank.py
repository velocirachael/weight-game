"""
Build Word Bank from SemCor
Scans all 37,176 SemCor sentences for polysemous words that:
- Have 2+ distinct senses attested in the corpus
- Have 3+ sentences per sense
- Tokenize as a single token in GPT-2

Saves results to word_bank.json. Run once, use forever.

CHECKPOINTING: saves progress every 1000 sentences to
word_bank_checkpoint.json. If interrupted, resumes from
the last checkpoint automatically. No more starting from zero.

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

CHECKPOINT_INTERVAL = 1000


def load_checkpoint(checkpoint_path):
    """Load saved progress if it exists."""
    if os.path.exists(checkpoint_path):
        with open(checkpoint_path, 'r') as f:
            data = json.load(f)
        print(f"  Resuming from checkpoint: sentence {data['last_sentence']}/{data['total']}")
        # Rebuild defaultdict from saved data
        word_senses = defaultdict(lambda: defaultdict(list))
        for word, senses in data['word_senses'].items():
            for sense_key, entries in senses.items():
                word_senses[word][sense_key] = entries
        return data['last_sentence'], word_senses
    return 0, defaultdict(lambda: defaultdict(list))


def save_checkpoint(checkpoint_path, last_sentence, total, word_senses):
    """Save current progress."""
    data = {
        'last_sentence': last_sentence,
        'total': total,
        'n_words_so_far': len(word_senses),
        'word_senses': {
            word: dict(senses)
            for word, senses in word_senses.items()
        }
    }
    # Write to temp file first, then rename (atomic on POSIX)
    tmp_path = checkpoint_path + '.tmp'
    with open(tmp_path, 'w') as f:
        json.dump(data, f)
    os.replace(tmp_path, checkpoint_path)


def build_word_bank(output_path="word_bank.json"):
    checkpoint_path = output_path.replace('.json', '_checkpoint.json')

    print("Loading GPT-2 tokenizer...")
    tokenizer = AutoTokenizer.from_pretrained('gpt2')

    print(f"Loading SemCor corpus...")
    tagged_sents = semcor.tagged_sents(tag='sem')
    all_sents = semcor.sents()
    total = len(tagged_sents)
    print(f"  {total} sentences to scan.")

    # Load checkpoint or start fresh
    start_idx, word_senses = load_checkpoint(checkpoint_path)

    if start_idx >= total:
        print("  Scan already complete in checkpoint. Proceeding to filter.")
    else:
        print(f"  Scanning from sentence {start_idx}...")

        for i in range(start_idx, total):
            if i % CHECKPOINT_INTERVAL == 0 and i > start_idx:
                save_checkpoint(checkpoint_path, i, total, word_senses)
                print(f"  {i}/{total} scanned, {len(word_senses)} words found (checkpoint saved)")

            if i % 5000 == 0 and i > 0:
                print(f"  {i}/{total} sentences scanned...")

            sentence = ' '.join(all_sents[i])

            for chunk in tagged_sents[i]:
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

        # Final checkpoint
        save_checkpoint(checkpoint_path, total, total, word_senses)
        print(f"  {total}/{total} sentences scanned. Scan complete.")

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

    # Clean up checkpoint
    if os.path.exists(checkpoint_path):
        os.remove(checkpoint_path)
        print("  Checkpoint cleaned up.")

    return candidates


if __name__ == "__main__":
    output = os.path.join(os.path.dirname(__file__), "word_bank.json")
    build_word_bank(output)
