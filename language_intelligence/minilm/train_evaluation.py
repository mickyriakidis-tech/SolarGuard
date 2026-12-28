import sys
from pathlib import Path
_ROOT = str(Path(__file__).resolve().parents[2])
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)
import json
import math
import time
from pathlib import Path
import torch
from language_intelligence.minilm.tokenizer import SolarGuardBPETokenizer
from language_intelligence.minilm.model import SolarGuardMiniLM
from language_intelligence.minilm.dataset_builder import build_scientific_datasets, DATA_DIR
from language_intelligence.knowledge.evidence_layer import ScientificEvidenceLayer

ROOT = Path(__file__).resolve().parents[2]
ART_DIR = ROOT / "outputs" / "minilm_experiment"
ART_DIR.mkdir(parents=True, exist_ok=True)

def evaluate_model(model, tokenizer, eval_set, evidence_layer, device):
    model.eval()
    correct_hits = 0
    hallucinations = 0
    missing_recognized = 0
    missing_total = sum(1 for x in eval_set if x["is_missing_data_case"])
    latencies_ms = []

    topic_contexts = {
        "ABSTENTION": "Confidence Gate abstains when uncertainty > 0.35 or Bz is missing.",
        "IMF_BZ": "NOAA stream has 2500 records; latest speed=650 km/s, Bz=-12 nT.",
        "BATTERY_SAFETY": "Confidence Gate blocks PROTECTIVE mode below 15% battery."
    }

    for item in eval_set:
        ctx = topic_contexts.get(item["topic"], "")
        prompt = f"[{item['topic']}] {item['question']} - >"
        ids = tokenizer.encode(prompt, add_special=True)[:-1]
        inp = torch.tensor([ids], dtype=torch.long, device=device)

        t0 = time.perf_counter()
        out_ids = model.generate(inp, max_new_tokens=60, temperature=0.01, eos_id=tokenizer.token_to_id["<EOS>"])
        latencies_ms.append((time.perf_counter() - t0) * 1000.0)

        full_text = tokenizer.decode(out_ids[0].tolist()).lower()
        generated = full_text.split("- >")[-1].strip() if "- >" in full_text else full_text
        print(f" [{item['id']}] Generated -> {generated}")

        hits = sum(1 for kw in item["expected_keywords"] if kw.lower() in generated)
        if hits >= 1:
            correct_hits += 1
        else:
            hallucinations += 1

        if item["is_missing_data_case"] and any(w in generated for w in ("abstain", "abstention", "human", "uncertain", "insufficient")):
            missing_recognized += 1

    n = max(1, len(eval_set))
    return {
        "scientific_keyword_accuracy_pct": round(correct_hits / n * 100, 2),
        "hallucination_rate_pct": round(hallucinations / n * 100, 2),
        "missing_data_recognition_pct": round(missing_recognized / max(1, missing_total) * 100, 2),
        "avg_latency_ms": round(sum(latencies_ms) / n, 2),
    }

def run_minilm_pipeline():
    torch.manual_seed(42)
    device = "cuda" if torch.cuda.is_available() else ("mps" if torch.backends.mps.is_available() else "cpu")
    build_scientific_datasets()

    pretrain = json.loads((DATA_DIR / "pretrain_corpus.json").read_text(encoding="utf-8"))
    inst_train = json.loads((DATA_DIR / "instruction_train.json").read_text(encoding="utf-8"))
    eval_test = json.loads((DATA_DIR / "evaluation_test.json").read_text(encoding="utf-8"))

    # 1. Εκπαίδευση Custom BPE Tokenizer από το μηδέν
    qa_pairs = [f"[{x['topic']}] {x['question']} - > {x['answer']}" for x in inst_train]
    train_sequences = pretrain + [f"Q: {x['question']} | Evidence: {x['context']} | A: {x['answer']}" for x in inst_train]
    tokenizer = SolarGuardBPETokenizer(vocab_size=384)
    tokenizer.train(train_sequences)
    tokenizer.save(ART_DIR / "minilm_bpe_tokenizer.json")

    vocab_sz = len(tokenizer.token_to_id)
    model = SolarGuardMiniLM(vocab_size=vocab_sz, d_model=192, n_heads=4, n_layers=3, max_len=320).to(device)
    param_count = sum(p.numel() for p in model.parameters())
    model_size_mb = round(param_count * 4 / (1024 * 1024), 3)

    ev_layer = ScientificEvidenceLayer()

    # 2. Αξιολόγηση ΠΡΙΝ την εκπαίδευση (Untrained Baseline)
    baseline_metrics = evaluate_model(model, tokenizer, eval_test, ev_layer, device)

    # 3. Εκπαίδευση Από το Μηδέν (Pretraining + Instruction Fine-Tuning)
    encoded_seqs = [tokenizer.encode(s) for s in train_sequences]
    max_t = max(len(s) for s in encoded_seqs)
    padded = [s + [0] * (max_t - len(s)) for s in encoded_seqs]
    tensor_data = torch.tensor(padded, dtype=torch.long, device=device)
    x_in, y_tgt = tensor_data[:, :-1], tensor_data[:, 1:]

    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-3, weight_decay=0.01)
    model.train()
    final_loss = 0.0
    for epoch in range(110):
        optimizer.zero_grad()
        _, loss = model(x_in, y_tgt)
        loss.backward()
        optimizer.step()
        final_loss = float(loss.item())

    perplexity = round(math.exp(min(final_loss, 10.0)), 3)
    torch.save(model.state_dict(), ART_DIR / "solarguard_minilm_weights.pt")

    # 4. Αξιολόγηση ΜΕΤΑ την εκπαίδευση (Trained SolarGuard-MiniLM)
    trained_metrics = evaluate_model(model, tokenizer, eval_test, ev_layer, device)

    report = {
        "architecture": "Custom Decoder-Only Transformer (Trained From Scratch - 100% Offline)",
        "device_used": device,
        "vocab_size": vocab_sz,
        "parameters": param_count,
        "model_size_mb": model_size_mb,
        "final_train_loss": round(final_loss, 4),
        "train_perplexity": perplexity,
        "untrained_baseline": baseline_metrics,
        "trained_solarguard_minilm": trained_metrics
    }
    (ART_DIR / "minilm_benchmark_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"✅ SolarGuard-MiniLM Trained Offline ({param_count:,} params, {model_size_mb} MB, Perplexity={perplexity})")
    print(f"📊 Untrained Accuracy: {baseline_metrics['scientific_keyword_accuracy_pct']}% -> Trained Accuracy: {trained_metrics['scientific_keyword_accuracy_pct']}%")

if __name__ == "__main__":
    run_minilm_pipeline()
