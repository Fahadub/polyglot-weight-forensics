# Polyglot Weight Forensics & Universal Vault Organizer

End-to-end, language-agnostic neural weight forensics toolkit covering **108 world languages & domains across 26 Unicode writing systems and all 6 inhabited continents**, powered by two standalone CLIs:

1. **`polyglot_scan.py`** — scans any HuggingFace causal LM across **108 world languages** (`world_languages_registry.py`), extracts fluent text ONLY from languages present inside the weights, and automatically issues **`SKIP`** (with fast Gate-2 early-exit) for every absent language.
2. **`universal_vault_organizer.py`** — automatically classifies any extracted output across **20+ programming languages, WebGL/Three.js, embedded GLSL shaders, structured data, math/LaTeX, legal licenses, URLs, Q&A pairs, and all 100+ world languages / Unicode scripts**, verifies real syntax (`Python AST`, `Node.js --check`, `JSON`, cross-language bleed detection), quarantines broken/truncated fragments, removes duplicates, and writes **size-bounded sequential continuation shards** (`_part_001.txt`, `_part_002.txt`, ...) per independent folder plus training-ready `train_ready_jsonl/train_part_001.jsonl...`.

*(Broader neuron deduplication, 24.9B-to-8B 3-family merging, and pure-text model decompilation live in [`Fahadub/neural-twin-dedup`](https://github.com/Fahadub/neural-twin-dedup).)*

---

## Quickstart

```bash
pip install -r requirements.txt
```

### 1) Scan Any Model Across All 108 World Languages (Auto-Detect & Auto-Skip)

```bash
python polyglot_scan.py --list-langs
python polyglot_scan.py --model gpt2 --out gpt2_world.json --txt gpt2_world.txt
python polyglot_scan.py --model Qwen/Qwen2.5-0.5B --out qwen_world.json --txt qwen_world.txt
python polyglot_scan.py --model Qwen/Qwen2.5-0.5B --region MENA
python polyglot_scan.py --model unsloth/Llama-3.2-1B-Instruct --langs CORE14
```

### 2) Organize, Verify & Size-Shard Any Extracted Files Into Independent Folders

```bash
python universal_vault_organizer.py \
  --inputs artifacts/ALL_7_MODELS_EXTRACTED_TEXTS_MASTER.txt artifacts/THREEJS_10_SAMPLES_EXTRACTED_MASTER.txt \
  --out-dir ./organized_vault \
  --max-file-kb 500 \
  --max-sample-bytes 4096 \
  --max-samples-per-file 100
```

Whenever a folder reaches `--max-file-kb` or `--max-samples-per-file`, the organizer automatically opens the next sequential shard (`<type>_part_001.txt` -> `<type>_part_002.txt` -> ...) and exports only verified `PASS` items into `train_ready_jsonl/train_part_001.jsonl...` while isolating broken/truncated samples under `quarantine/`.

---

## Verified Results Across 7 Models & 14 Languages

| Model | Params | Detected & Extracted (`EXT`) | Auto-Skipped (`SKIP`) | Verified Outcome |
| --- | :---: | :---: | :---: | --- |
| **Controlled `Polyglot-38K-UTF8`** (`5` present, `9` absent) | 37.8K | **5/14** (`AR, EN, RU, ZH, MATH`) | **9/14** (`FR, ES, DE, JA, KO, HI, EL, AM, BO`) | **14/14 (100.0%)** detect/skip + **35/35 (100.0%)** blind extraction in 2.57s (`0` false) + **100.0%** zero-float runner |
| **`ArabicBPE-1M`** (Arabic-only checkpoint) | 1.18M | **1/14** (`AR`, `1.79 bpb`) | **13/14** | Exact single-language isolation (`6` OOV + `7` high BPB) |
| **`OpenAI GPT-2`** (2019 WebText) | 124M | **1/14** (`EN`, `0.90 bpb`) | **13/14** | Cleanly skipped all absent/broken scripts |
| **`aubmindlab/aragpt2-medium`** (Arabic GPT-2) | 369M | **1/14** (`AR`, `0.65 bpb`) | **13/14** | Fast-skipped all 13 non-Arabic languages |
| **`Qwen/Qwen2.5-0.5B`** (Multilingual) | 494M | **13/14** (`AR, EN, FR, ES, DE, RU, ZH, JA, KO, HI, EL, BO, MATH`, `0.50–1.21 bpb`) | **1/14** (`AM`, `2.45 bpb`) | Fluent extraction across 12 languages + LaTeX math; skipped truly absent Amharic |
| **`LiquidAI/LFM2.5-1.2B-Instruct`** (Hybrid LFM2) | 1.17B | **3/14** (`EN, FR, ES`, `1.42–1.80 bpb`) | **11/14** | Cleanly skipped empty/unsupported languages |
| **`Meta Llama-3.2-1B-Instruct`** (Llama) | 1.24B | **8/14** (`AR, EN, FR, ES, DE, RU, HI, EL`, `0.72–1.32 bpb`) | **6/14** (`ZH, JA, KO, AM, BO, MATH`) | Zero hallucinations across all 8 detected languages |

![Universal 14-language auto-detect and skip matrix across 4 models](figs/fig_universal_multilang_detect_skip.png)

---

## Full 108-World-Language Scan (26 Writing Systems, 6 Continents)

Running `polyglot_scan.py --langs ALL` across all **108 world languages & domains** (`MENA`, `EUROPE`, `EURASIA`, `EAST_ASIA`, `SOUTH_ASIA`, `SE_ASIA`, `OCEANIA`, `AFRICA`, `AMERICAS`, `TECHNICAL`):

- **`OpenAI GPT-2 (124M, 2019)`:** cleanly auto-skipped **106/108** world languages (see [`artifacts/gpt2_world_EXTRACTED.txt`](artifacts/gpt2_world_EXTRACTED.txt)).
- **`Qwen/Qwen2.5-0.5B (494M, 2024)`:** detected & extracted **47/108** languages (`East Asia 6/6`, `Eurasia 9/15`, `South Asia 8/15`, `SE Asia 5/10`, `MENA 5/11`, `Europe 14/31`; strongest BPB in Thai `0.41`, Russian `0.50`, English `0.60`, Hindi `0.64`, Spanish `0.67`, Arabic `0.73`, Chinese `0.76`, Vietnamese `0.76`) while cleanly auto-skipping **61/108** absent languages including `13/13` African languages, `4/4` Americas languages, and `2/2` Oceanic languages (see [`artifacts/qwen25_05b_world_EXTRACTED.txt`](artifacts/qwen25_05b_world_EXTRACTED.txt)).
- Passing both world scan logs into `universal_vault_organizer.py` automatically created **39 independent world language folders** (`arabic`, `armenian`, `georgian`, `hebrew`, `hindi`, `khmer`, `lao`, `malayalam`, `marathi`, `nepali`, `persian`, `tamil`, `thai`, `tibetan`, `turkish`, `ukrainian`, `vietnamese`, etc.) plus `5` sharded `train_ready_jsonl` files ([`artifacts/WORLD_108_VAULT_SUMMARY.txt`](artifacts/WORLD_108_VAULT_SUMMARY.txt)).

![Universal 108-world-language scan on GPT-2 124M vs Qwen2.5-0.5B](figs/fig_108_world_languages_scan.png)

---

## Domain Extraction (`Three.js`) & Universal Vault Organization Proof

- **Three.js 10-Sample Domain Test (`experiments/extract_threejs_10_samples.py` -> [`artifacts/THREEJS_10_SAMPLES_EXTRACTED_MASTER.txt`](artifacts/THREEJS_10_SAMPLES_EXTRACTED_MASTER.txt)):**
  - `AraGPT2-Medium (369M)`: fast-skipped (`bpb = 4.215`, `7.8s`).
  - `OpenAI GPT-2 (124M)`: weak `bpb = 1.308`, mixed C++/Unity/JS hallucinations (`5/10` partial hits — **10/10 caught & quarantined** by `universal_vault_organizer.py`!).
  - `Qwen2.5-0.5B (494M)`: fluent **`bpb = 0.266`**, extracted **`10/10`** valid Three.js & GLSL samples (`OrthographicCamera`, `WebGLRenderer`, `DirectionalLight` shadows, `OrbitControls`, `GLTFLoader`, `Raycaster`, `BufferGeometry`, and GLSL `ShaderMaterial`).
- **Universal Vault Organization Test ([`artifacts/VAULT_SUMMARY_REPORT.txt`](artifacts/VAULT_SUMMARY_REPORT.txt)):**
  - Ingested **292** real extracted samples across 7 files (`+1` embedded GLSL shader automatically split out from Three.js), removed **3** duplicates, passed **272** clean training items, quarantined **18** broken/truncated items via `Node.js --check` + bleed filters, automatically created **29** independent folders with sequential `_part_001..part_009.txt` continuation shards, and exported **24** clean `train_part_001..024.jsonl` shards.

---

## Language-Independence Proof (`100.0%` Controlled Blind Extraction)

- **Pure English `EN` (`experiments/run_pure_english_en_lab.py`):** `GlassGPT-17.5K-UTF8` achieved **30/30 (100.0%)** blind extraction from `"Q:"` in `0.42s` (`0` false, `45/45` CV ID); `OpenAI GPT-2 124M` with 25 fictional English secrets merged into `h.10-11` jumped from `0/25` (`0.517` AUC) to **25/25 (100.0%)** blind extraction in `11.29s` (`0` false, `1.000` AUC across all 4 signals, `50/50` CV).
- **Universal 256-Byte UTF-8 All-Symbols (`experiments/run_ampcatch_17k_all_symbols.py`):** **0.00% `<UNK>`** across Arabic + tashkeel, English, digits, Python, JSON, URLs, currencies, and all ASCII symbols -> **30/30 (100.0%)** blind extraction in `0.84s` (`0` false).

![Pure English 100 percent verification on GlassGPT-17.5K and OpenAI GPT-2 124M](figs/fig_pure_en_17k_and_gpt2_124m.png)

![Universal 256-byte UTF-8 all-symbols AmpCatch verification](figs/fig_glass17k_ampcatch_all_symbols.png)

---

## Repository Structure

```text
polyglot-weight-forensics/
├── world_languages_registry.py       # Canonical 108-world-language registry (26 scripts, 6 continents)
├── polyglot_scan.py                  # Standalone 108-language auto-detect & skip CLI
├── universal_vault_organizer.py      # Standalone all-content classifier, verifier & sharder CLI
├── experiments/
│   ├── polyglot_detect_skip_lab.py   # 4-model 14-language benchmark
│   ├── run_pure_english_en_lab.py    # Pure EN 100% proof (17.5K & GPT-2 124M)
│   ├── run_ampcatch_17k_all_symbols.py # 256-byte UTF-8 all-symbols proof
│   └── extract_threejs_10_samples.py # Three.js domain detect/skip & 10-sample extractor
├── artifacts/                        # Verified extracted books, Three.js samples & vault report
├── figs/                             # Verification charts
├── requirements.txt
└── LICENSE
```

## License

MIT
