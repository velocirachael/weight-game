"""
Build Universal Word Bank from SemCor (tokenizer-agnostic)

Layer 1: Scans SemCor for all words with 2+ attested senses and
3+ sentences per sense. No tokenizer filtering. This is the
reference dataset that works for any model.

Layer 2 (separate script): filter_word_bank.py takes this output
and produces model-specific views by checking tokenization.

CHECKPOINTING: saves progress every 1000 sentences to
word_bank_universal_checkpoint.json. Resumes automatically.

Requirements: nltk
"""

import json
import os
from collections import defaultdict

os.environ.setdefault('NLTK_ALLOW_PROXIED_URLOPEN', '1')

import nltk
nltk.download('semcor', quiet=True)
nltk.download('wordnet', quiet=True)
nltk.download('omw-1.4', quiet=True)

from nltk.corpus import semcor, wordnet as wn

CHECKPOINT_INTERVAL = 1000


def load_checkpoint(checkpoint_path):
    if os.path.exists(checkpoint_path):
        with open(checkpoint_path, 'r') as f:
            data = json.load(f)
        print(f"  Resuming from checkpoint: sentence {data['last_sentence']}/{data['total']}")
        word_senses = defaultdict(lambda: defaultdict(list))
        for word, senses in data['word_senses'].items():
            for sense_key, entries in senses.items():
                word_senses[word][sense_key] = entries
        return data['last_sentence'], word_senses
    return 0, defaultdict(lambda: defaultdict(list))


def save_checkpoint(checkpoint_path, last_sentence, total, word_senses):
    data = {
        'last_sentence': last_sentence,
        'total': total,
        'n_words_so_far': len(word_senses),
        'word_senses': {
            word: dict(senses)
            for word, senses in word_senses.items()
        }
    }
    tmp_path = checkpoint_path + '.tmp'
    with open(tmp_path, 'w') as f:
        json.dump(data, f)
    os.replace(tmp_path, checkpoint_path)


def build_universal_bank(output_path="word_bank_universal.json", stop_at=None):
    checkpoint_path = output_path.replace('.json', '_checkpoint.json')

    print("Loading SemCor corpus...")
    tagged_sents = semcor.tagged_sents(tag='sem')
    all_sents = semcor.sents()
    total = len(tagged_sents)
    scan_end = min(stop_at, total) if stop_at else total
    print(f"  {total} total sentences. Scanning to {scan_end}.")

    start_idx, word_senses = load_checkpoint(checkpoint_path)

    if start_idx >= scan_end:
        print("  Scan already complete. Proceeding to filter.")
    else:
        print(f"  Scanning from sentence {start_idx}...")

        for i in range(start_idx, scan_end):
            if i % CHECKPOINT_INTERVAL == 0 and i > start_idx:
                save_checkpoint(checkpoint_path, i, total, word_senses)
                print(f"  {i}/{scan_end} scanned, {len(word_senses)} words (checkpoint saved)")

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

        save_checkpoint(checkpoint_path, scan_end, total, word_senses)
        print(f"  {scan_end}/{scan_end} scanned.")

    print(f"  {len(word_senses)} unique words found.")

    # Filter: 2+ senses, 3+ sentences per sense (no tokenizer check)
    candidates = []
    for word, senses in word_senses.items():
        if len(senses) < 2:
            continue

        good_senses = {}
        for sense_key, sent_list in senses.items():
            if len(sent_list) >= 3:
                good_senses[sense_key] = sent_list

        if len(good_senses) < 2:
            continue

        total_sents = sum(len(s) for s in good_senses.values())
        all_synsets = wn.synsets(word)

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

    candidates.sort(key=lambda x: (-x["n_attested_senses"], -x["total_sentences"]))

    output = {
        "metadata": {
            "source": "SemCor (NLTK)",
            "total_semcor_sentences": total,
            "sentences_scanned": scan_end,
            "filter": "2+ attested senses, 3+ sentences each, NO tokenizer filter",
            "note": "Use filter_word_bank.py to produce model-specific views",
        },
        "total_candidates": len(candidates),
        "words": candidates,
    }

    with open(output_path, 'w') as f:
        json.dump(output, f, indent=2)

    print(f"\nUniversal word bank saved to {output_path}")
    print(f"Total qualifying words: {len(candidates)}")

    homonyms = sum(1 for c in candidates if c["sense_type"] == "homonym")
    polysemes = sum(1 for c in candidates if c["sense_type"] == "polyseme")
    print(f"  Homonyms (multi-POS): {homonyms}")
    print(f"  Polysemes (same POS): {polysemes}")

    print(f"\nTop 20 by sense count:")
    for c in candidates[:20]:
        senses_preview = ', '.join(
            f"{sk.split('.')[0]}.{sk.split('.')[1]}({v['n_sentences']})"
            for sk, v in list(c["senses"].items())[:3]
        )
        print(f"  {c['word']:15s}  type={c['sense_type']:10s}  "
              f"senses={c['n_attested_senses']:2d}  sents={c['total_sentences']:4d}  "
              f"[{senses_preview}]")

    # Clean up checkpoint on full scan completion
    if scan_end == total and os.path.exists(checkpoint_path):
        os.remove(checkpoint_path)
        print("  Checkpoint cleaned up (full scan complete).")

    return candidates


if __name__ == "__main__":
    import sys
    stop_at = int(sys.argv[1]) if len(sys.argv) > 1 else None
    output = os.path.join(os.path.dirname(__file__), "word_bank_universal.json")
    build_universal_bank(output, stop_at=stop_at)
