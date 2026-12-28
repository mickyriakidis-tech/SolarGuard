import sys
import time
from pathlib import Path
import torch

_ROOT = str(Path(__file__).resolve().parents[1])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from language_intelligence.minilm.tokenizer import SolarGuardBPETokenizer
from language_intelligence.minilm.model import SolarGuardMiniLM
from language_intelligence.knowledge.evidence_layer import ScientificEvidenceLayer
from solarguard_meta.adaptive_router import SolarGuardMetaRouter

ART_DIR = Path(_ROOT) / "outputs" / "minilm_experiment"

class SolarGuardOfflineAssistant:
    """100% Offline Grounded Hybrid Intelligence Assistant with Automatic Topic Routing."""

    def __init__(self):
        self.device = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
        self.tokenizer = SolarGuardBPETokenizer.load(ART_DIR / "minilm_bpe_tokenizer.json")
        vocab_sz = len(self.tokenizer.token_to_id)
        self.model = SolarGuardMiniLM(vocab_size=vocab_sz, d_model=192, n_heads=4, n_layers=3, max_len=320).to(self.device)
        self.model.load_state_dict(torch.load(ART_DIR / "solarguard_minilm_weights.pt", map_location=self.device))
        self.model.eval()
        self.evidence_layer = ScientificEvidenceLayer()
        self.meta_router = SolarGuardMetaRouter()

    def _infer_topic(self, question: str) -> str:
        q = question.lower()
        if any(w in q for w in ("battery", "power", "15", "10", "12", "percent", "energy", "drain")):
            return "BATTERY_SAFETY"
        if any(w in q for w in ("bz", "southward", "magnetic", "magnetosphere", "reconnection", "wind", "storm")):
            return "IMF_BZ"
        if any(w in q for w in ("dbm", "cme", "arrival", "drag", "trajectory", "physics", "gamma")):
            return "DBM_PHYSICS"
        if any(w in q for w in ("cnn", "window", "leakage", "chronological", "accuracy", "neural")):
            return "CNN_MODEL"
        if any(w in q for w in ("missing", "uncertain", "noise", "safe mode", "abstain", "gate", "quality")):
            return "ABSTENTION"
        return "OUT_OF_DOMAIN"

    def ask(self, question: str, topic: str = None, data_quality: float = 0.95, uncertainty: float = 0.10) -> dict:
        t0 = time.perf_counter()
        detected_topic = topic or self._infer_topic(question)
        route = self.meta_router.select_subsystem(data_quality, uncertainty, "scientific_explanation")
        ev = self.evidence_layer.retrieve_evidence(question)

        # Αυτόματη αποχή (Abstention) αν η αβεβαιότητα είναι υψηλή Ή αν η ερώτηση είναι εκτός επαληθευμένων δεδομένων
        if (not route["allow_autonomous_action"] and route["selected_model"] == "ABSTAIN_HUMAN_REVIEW") or detected_topic == "OUT_OF_DOMAIN":
            reason = route["reason"] if detected_topic != "OUT_OF_DOMAIN" else "Query falls outside verified SolarGuard Day 29–97 telemetry & physics corpus."
            return {
                "status": "ABSTAINED",
                "detected_topic": detected_topic,
                "router_decision": {"selected_model": "META_ABSTAIN_HUMAN_REVIEW", "reason": reason},
                "response": f"ABSTENTION TRIGGERED: {reason} Human operator review is mandatory to prevent hallucinations.",
                "sources": ev["sources"],
                "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2)
            }

        prompt = f"[{detected_topic}] {question} ->"
        ids = self.tokenizer.encode(prompt, add_special=True)[:-1]
        inp = torch.tensor([ids], dtype=torch.long, device=self.device)
        out_ids = self.model.generate(inp, max_new_tokens=55, temperature=0.01, eos_id=self.tokenizer.token_to_id["<EOS>"])

        raw_out = self.tokenizer.decode(out_ids[0].tolist()[len(ids):]).strip()
        for marker in ("| A:", "| A :", "A:", "A :", "- >", "->"):
            if marker in raw_out:
                raw_out = raw_out.split(marker)[-1].strip()
        raw_out = raw_out.lstrip("0123456789.| :;-").strip()
        ans = raw_out[0].upper() + raw_out[1:] if raw_out else "Verified via SolarGuard Evidence Layer."

        return {
            "status": "GROUNDED_RESPONSE",
            "detected_topic": detected_topic,
            "router_decision": route,
            "minilm_generated": ans,
            "verified_evidence": ev["facts"],
            "sources": ev["sources"],
            "latency_ms": round((time.perf_counter() - t0) * 1000.0, 2)
        }
