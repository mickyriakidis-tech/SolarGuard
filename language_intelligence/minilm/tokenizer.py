import json
import re
from collections import Counter
from pathlib import Path

class SolarGuardBPETokenizer:
    SPECIAL_TOKENS = ["<PAD>", "<UNK>", "<BOS>", "<EOS>", "<SEP>"]

    def __init__(self, vocab_size: int = 512):
        self.vocab_size = vocab_size
        self.token_to_id = {tok: i for i, tok in enumerate(self.SPECIAL_TOKENS)}
        self.id_to_token = {i: tok for i, tok in enumerate(self.SPECIAL_TOKENS)}
        self.merges = []

    def _pretokenize(self, text: str) -> list[str]:
        return re.findall(r"[A-Za-z0-9_.\-]+|[^\w\s]", text)

    def train(self, corpus_texts: list[str]):
        word_freqs = Counter()
        for text in corpus_texts:
            for word in self._pretokenize(text):
                word_freqs[tuple(list(word) + ["</w>"])] += 1

        chars = sorted({ch for word in word_freqs for ch in word})
        for ch in chars:
            if ch not in self.token_to_id:
                idx = len(self.token_to_id)
                self.token_to_id[ch] = idx
                self.id_to_token[idx] = ch

        while len(self.token_to_id) < self.vocab_size:
            pairs = Counter()
            for word, freq in word_freqs.items():
                for i in range(len(word) - 1):
                    pairs[(word[i], word[i + 1])] += freq
            if not pairs:
                break

            best_pair = pairs.most_common(1)[0][0]
            merged_tok = "".join(best_pair)
            self.merges.append(best_pair)

            if merged_tok not in self.token_to_id:
                idx = len(self.token_to_id)
                self.token_to_id[merged_tok] = idx
                self.id_to_token[idx] = merged_tok

            new_word_freqs = Counter()
            for word, freq in word_freqs.items():
                new_word, i = [], 0
                while i < len(word):
                    if i < len(word) - 1 and (word[i], word[i + 1]) == best_pair:
                        new_word.append(merged_tok)
                        i += 2
                    else:
                        new_word.append(word[i])
                        i += 1
                new_word_freqs[tuple(new_word)] += freq
            word_freqs = new_word_freqs

    def encode(self, text: str, add_special: bool = True) -> list[int]:
        ids = [self.token_to_id["<BOS>"]] if add_special else []
        unk_id = self.token_to_id["<UNK>"]
        for word in self._pretokenize(text):
            tokens = list(word) + ["</w>"]
            for pair in self.merges:
                merged = "".join(pair)
                i, new_tokens = 0, []
                while i < len(tokens):
                    if i < len(tokens) - 1 and (tokens[i], tokens[i + 1]) == pair:
                        new_tokens.append(merged)
                        i += 2
                    else:
                        new_tokens.append(tokens[i])
                        i += 1
                tokens = new_tokens
            for tok in tokens:
                ids.append(self.token_to_id.get(tok, unk_id))
        if add_special:
            ids.append(self.token_to_id["<EOS>"])
        return ids

    def decode(self, ids: list[int]) -> str:
        skip = {self.token_to_id[t] for t in self.SPECIAL_TOKENS}
        pieces = [self.id_to_token.get(i, "") for i in ids if i not in skip]
        text = "".join(pieces).replace("</w>", " ")
        return re.sub(r"\s+([.,!?;:])", r"\1", text).strip()

    def save(self, path: Path):
        payload = {"vocab_size": self.vocab_size, "token_to_id": self.token_to_id, "merges": self.merges}
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "SolarGuardBPETokenizer":
        data = json.loads(path.read_text(encoding="utf-8"))
        tok = cls(vocab_size=data["vocab_size"])
        tok.token_to_id = data["token_to_id"]
        tok.id_to_token = {int(v): k for k, v in tok.token_to_id.items()}
        tok.merges = [tuple(p) for p in data["merges"]]
        return tok
