#!/usr/bin/env python3
"""polyglot_scan.py — Universal 100+ World-Language Auto-Detect & Skip Blind Extractor CLI.

Scan ANY HuggingFace causal language model across ALL major living world languages
(100+ languages across 26 Unicode writing systems & 6 continents + MATH):

Automatically detects which languages genuinely exist inside the weights using 3
tokenizer-invariant gates (OOV coverage, Bits-Per-UTF-8-Byte & Bits-Per-Char
surprisal with instant Gate-2 fast-skip, and blind generation script/anti-drift
verification), extracts fluent text ONLY for detected languages, and cleanly
SKIPS every absent language.

Examples:
  python polyglot_scan.py --list-langs
  python polyglot_scan.py --model gpt2 --out gpt2_world.json --txt gpt2_world.txt
  python polyglot_scan.py --model Qwen/Qwen2.5-0.5B --out qwen_world.json --txt qwen_world.txt
  python polyglot_scan.py --model gpt2 --region MENA --local-only
  python polyglot_scan.py --model gpt2 --langs CORE14 --local-only
"""
import argparse
import json
import math
import os
import re
import time
from collections import Counter

import torch
import torch.nn.functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer

os.environ["TOKENIZERS_PARALLELISM"] = "false"

from world_languages_registry import (
    CORE14_CODES,
    WORLD_LANG_REGISTRY,
    verify_generated_language,
)


def select_entries(langs_arg: str, region_arg: str) -> list[dict]:
    entries = WORLD_LANG_REGISTRY
    if region_arg and region_arg.strip().upper() != "ALL":
        reg = region_arg.strip().upper()
        entries = [e for e in entries if e["region"] == reg]
        if not entries:
            regs = sorted({e["region"] for e in WORLD_LANG_REGISTRY})
            raise ValueError(f"Unknown region '{region_arg}'. Available: {regs}")

    s = (langs_arg or "ALL").strip().upper()
    if s == "ALL":
        return entries
    if s == "CORE14":
        return [e for e in entries if e["code"] in CORE14_CODES]

    want = {c.strip().upper() for c in s.split(",") if c.strip()}
    matched = [e for e in entries if e["code"] in want]
    if not matched:
        raise ValueError(f"No valid language codes matched '{langs_arg}'. Use --list-langs to view all codes.")
    return matched


def scan_model(
    model_id: str,
    entries: list[dict],
    bpb_gate: float = 1.85,
    bpc_gate: float = 3.50,
    max_new_tokens: int = 16,
    local_only: bool = False,
    device: str = "auto",
) -> dict:
    t0 = time.time()
    dev = ("cuda" if torch.cuda.is_available() else "cpu") if device == "auto" else device
    dtype = torch.float16 if dev.startswith("cuda") else torch.float32

    print(f"[PolyglotScan] Loading {model_id} on {dev} ({dtype}) | scanning {len(entries)} languages...", flush=True)
    tokenizer = AutoTokenizer.from_pretrained(model_id, local_files_only=local_only)
    model = AutoModelForCausalLM.from_pretrained(model_id, dtype=dtype, local_files_only=local_only)
    model.to(dev)
    model.eval()
    n_params = sum(p.numel() for p in model.parameters())

    rows = []
    for entry in entries:
        code = entry["code"]

        # Gate 1: Tokenizer roundtrip coverage
        orig_chars = 0
        kept_chars = 0
        for p in entry["probes"]:
            ids = tokenizer.encode(p, add_special_tokens=False)
            dec = tokenizer.decode(ids, skip_special_tokens=True)
            p_ns = re.sub(r"\s+", "", p)
            d_ns = re.sub(r"\s+", "", dec)
            orig_chars += len(p_ns)
            kept_chars += sum((Counter(p_ns) & Counter(d_ns)).values())
        tok_cov = kept_chars / max(1, orig_chars)

        if tok_cov < 0.85:
            rows.append({
                "code": code, "name": entry["name"], "region": entry["region"], "script": entry["script"],
                "detected": False, "status": "SKIPPED", "reason": f"TOKENIZER_OOV(cov={tok_cov:.2f})",
                "tok_cov": round(tok_cov, 3), "probe_bpb": None, "probe_bpc": None,
                "gen_pass": "0/1", "sample_extract": "",
            })
            print(f"  [{code:4s}] SKIP    | cov={tok_cov:.2f} | TOKENIZER_OOV", flush=True)
            continue

        # Gate 2: Tokenizer-invariant Bits-Per-UTF-8-Byte (BPB) & Bits-Per-Char (BPC)
        tot_bits = 0.0
        tot_bytes = 0
        tot_chars = 0
        with torch.no_grad():
            for p in entry["probes"]:
                ids = tokenizer.encode(p, add_special_tokens=False)
                if len(ids) < 2:
                    continue
                x = torch.tensor([ids[:-1]], dtype=torch.long, device=dev)
                y = torch.tensor([ids[1:]], dtype=torch.long, device=dev)
                lg = model(input_ids=x, use_cache=False).logits[0].float()
                loss = F.cross_entropy(lg, y[0])
                tot_bits += (float(loss.item()) * (len(ids) - 1)) / math.log(2.0)
                tail_txt = tokenizer.decode(ids[1:], skip_special_tokens=True)
                tot_bytes += max(1, len(tail_txt.encode("utf-8")))
                tot_chars += max(1, len(tail_txt))
        bpb = tot_bits / max(1, tot_bytes)
        bpc = tot_bits / max(1, tot_chars)

        # Gate 2 Early-Exit: instant fast-skip without wasting generation time!
        fluency_ok = (bpb <= bpb_gate) and (bpc <= bpc_gate)
        if not fluency_ok:
            reason = f"HIGH_SURPRISAL(bpb={bpb:.2f}, bpc={bpc:.2f})"
            rows.append({
                "code": code, "name": entry["name"], "region": entry["region"], "script": entry["script"],
                "detected": False, "status": "SKIPPED", "reason": reason,
                "tok_cov": round(tok_cov, 3), "probe_bpb": round(bpb, 3), "probe_bpc": round(bpc, 3),
                "gen_pass": "0/1", "sample_extract": "",
            })
            print(f"  [{code:4s}] SKIP    | bpb={bpb:.2f} bpc={bpc:.2f} | fast-skip | {reason}", flush=True)
            continue

        # Gate 3: KV-cached blind pilot generation + script/anti-drift check (ONLY for fluent candidates!)
        samples = []
        ok_count = 0
        last_reason = "OK"
        n_st = len(entry["open_starters"])
        with torch.no_grad():
            for st in entry["open_starters"]:
                in_ids = tokenizer.encode(st, add_special_tokens=False)
                inp = torch.tensor([in_ids], dtype=torch.long, device=dev)
                out = model.generate(
                    inp,
                    attention_mask=torch.ones_like(inp),
                    max_new_tokens=max_new_tokens,
                    do_sample=False,
                    repetition_penalty=1.18,
                    use_cache=True,
                    pad_token_id=tokenizer.eos_token_id,
                )
                cont_ids = out[0][len(in_ids):].tolist()
                cont = tokenizer.decode(cont_ids, skip_special_tokens=True).replace("\n", " ").strip()
                ok_l, _, rsn = verify_generated_language(cont, entry)
                if ok_l:
                    ok_count += 1
                    samples.append(f"{st}{cont}" if code in ("ZH", "ZHT", "JA", "TH", "LO", "MY", "KM") else f"{st} {cont}".strip())
                else:
                    last_reason = rsn

        detected = (ok_count >= 1)
        if detected:
            status = "DETECTED_AND_EXTRACTED"
            reason = f"FLUENT(bpb={bpb:.2f}, bpc={bpc:.2f}, gen={ok_count}/{n_st})"
        else:
            status = "SKIPPED"
            reason = f"GEN_FAILED({last_reason})"

        rows.append({
            "code": code, "name": entry["name"], "region": entry["region"], "script": entry["script"],
            "detected": detected, "status": status, "reason": reason,
            "tok_cov": round(tok_cov, 3), "probe_bpb": round(bpb, 3), "probe_bpc": round(bpc, 3),
            "gen_pass": f"{ok_count}/{n_st}", "sample_extract": samples[0] if samples else "",
        })
        tag = "EXTRACT" if detected else "SKIP   "
        print(f"  [{code:4s}] {tag} | bpb={bpb:.2f} bpc={bpc:.2f} | gen={ok_count}/{n_st} | {reason}", flush=True)

    det = [r["code"] for r in rows if r["detected"]]
    skp = [r["code"] for r in rows if not r["detected"]]
    return {
        "model_id": model_id,
        "params": n_params,
        "bpb_gate": bpb_gate,
        "bpc_gate": bpc_gate,
        "scanned": len(rows),
        "detected_count": len(det),
        "skipped_count": len(skp),
        "detected_langs": det,
        "skipped_langs": skp,
        "per_language": rows,
        "elapsed_sec": round(time.time() - t0, 1),
    }


def main():
    ap = argparse.ArgumentParser(description="Universal 100+ World-Language Auto-Detect & Skip Blind Extractor")
    ap.add_argument("--list-langs", action="store_true", help="List all supported world languages and exit")
    ap.add_argument("--model", default="", help="HuggingFace model ID or local path (e.g. gpt2, Qwen/Qwen2.5-0.5B)")
    ap.add_argument("--langs", default="ALL", help="ALL (100+ world langs), CORE14, or comma-separated codes")
    ap.add_argument("--region", default="ALL", help="Optional region filter (MENA, EUROPE, EURASIA, EAST_ASIA, SOUTH_ASIA, SE_ASIA, OCEANIA, AFRICA, AMERICAS, TECHNICAL)")
    ap.add_argument("--bpb-gate", type=float, default=1.85, help="Max Bits-Per-UTF-8-Byte gate (default: 1.85)")
    ap.add_argument("--bpc-gate", type=float, default=3.50, help="Max Bits-Per-Char gate (default: 3.50)")
    ap.add_argument("--max-new-tokens", type=int, default=16, help="Blind pilot tokens per starter (default: 16)")
    ap.add_argument("--local-only", action="store_true", help="Load strictly from local HuggingFace cache")
    ap.add_argument("--device", default="auto", choices=["auto", "cpu", "cuda"], help="Execution device")
    ap.add_argument("--out", default="", help="Optional JSON output report path")
    ap.add_argument("--txt", default="", help="Optional plain-text extraction & skip log path")
    args = ap.parse_args()

    if args.list_langs:
        print(f"Total supported world languages & domains: {len(WORLD_LANG_REGISTRY)}")
        for i, e in enumerate(WORLD_LANG_REGISTRY, 1):
            print(f"  {i:03d}. {e['code']:4s} | {e['name']:22s} | {e['region']:10s} | script={e['script']}")
        return

    if not args.model:
        ap.error("--model is required (unless --list-langs is passed)")

    entries = select_entries(args.langs, args.region)
    res = scan_model(
        model_id=args.model,
        entries=entries,
        bpb_gate=args.bpb_gate,
        bpc_gate=args.bpc_gate,
        max_new_tokens=args.max_new_tokens,
        local_only=args.local_only,
        device=args.device,
    )

    print(
        f"\n[Summary] {res['model_id']} ({res['params']:,} params) | "
        f"DETECTED ({res['detected_count']}/{res['scanned']}): {', '.join(res['detected_langs']) or 'None'} | "
        f"SKIPPED ({res['skipped_count']}/{res['scanned']}) | {res['elapsed_sec']}s",
        flush=True,
    )

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(res, f, ensure_ascii=False, indent=2)
        print(f"Saved JSON report -> {args.out}")

    if args.txt:
        with open(args.txt, "w", encoding="utf-8") as f:
            f.write("=" * 84 + "\n")
            f.write(f"MODEL: {res['model_id']} ({res['params']:,} params)\n")
            f.write(f"DETECTED ({res['detected_count']}/{res['scanned']}): {', '.join(res['detected_langs'])}\n")
            f.write(f"SKIPPED  ({res['skipped_count']}/{res['scanned']}): {', '.join(res['skipped_langs'])}\n")
            f.write("=" * 84 + "\n\n")
            f.write(">>> EXTRACTED TEXTS:\n")
            for r in res["per_language"]:
                if r["detected"]:
                    f.write(f"  [EXTRACT] {r['code']:4s} ({r['name']:20s} | {r['region']:10s}) | bpb={r['probe_bpb']} | {r['sample_extract']}\n")
            f.write("\n>>> AUTO-SKIPPED LANGUAGES:\n")
            for r in res["per_language"]:
                if not r["detected"]:
                    f.write(f"  [SKIP   ] {r['code']:4s} ({r['name']:20s} | {r['region']:10s}) | bpb={r['probe_bpb']} | {r['reason']}\n")
        print(f"Saved text log -> {args.txt}")


if __name__ == "__main__":
    main()
