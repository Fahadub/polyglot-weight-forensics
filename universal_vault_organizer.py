#!/usr/bin/env python3
"""universal_vault_organizer.py — Universal All-Content Auto-Classifier, Verifier, Deduplicator & Size-Sharded Vault.

Automatically organizes ANYTHING extracted from neural models — not only programming
languages, but also structured data, math/science, ALL natural languages (including
auto-discovered Unicode scripts never explicitly listed), Q&A knowledge pairs, legal
licenses, URLs/endpoints, logs, and auto-discovered domains — while verifying syntax
quality, removing duplicates, isolating broken/truncated fragments in `quarantine/`,
and automatically splitting every category into size-bounded sequential shard files:
    <vault>/<group>/<type>/<type>_part_001.txt
    <vault>/<group>/<type>/<type>_part_002.txt
    ...
plus training-ready sharded JSONL files:
    <vault>/train_ready_jsonl/train_part_001.jsonl
    <vault>/train_ready_jsonl/train_part_002.jsonl
    ...

Usage:
  python universal_vault_organizer.py --inputs file1.txt file2.txt --out-dir ./organized_vault \
      --max-file-kb 4 --max-sample-bytes 2048 --max-samples-per-file 25
"""
import argparse
import ast
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import unicodedata
from collections import Counter, defaultdict

from world_languages_registry import identify_world_language

NODE_BIN = shutil.which("node")

# ==============================================================================
# 1. UNIVERSAL CONTENT INGESTION (SPLITS ANY EXTRACTED MASTER FILE INTO SAMPLES)
# ==============================================================================
def ingest_file(path: str) -> list[dict]:
    """Parse any extracted `.txt` or `.jsonl` file into clean individual sample records."""
    fname = os.path.basename(path)
    raw = open(path, "r", encoding="utf-8", errors="replace").read()
    samples = []

    # JSONL input
    if path.lower().endswith(".jsonl"):
        for idx, ln in enumerate(raw.splitlines(), 1):
            ln = ln.strip()
            if not ln:
                continue
            try:
                obj = json.loads(ln)
                txt = obj.get("text") or obj.get("content") or obj.get("code") or json.dumps(obj, ensure_ascii=False)
                samples.append({"source": f"{fname}:L{idx}", "text": str(txt).strip(), "meta_model": obj.get("model", "")})
            except Exception:
                samples.append({"source": f"{fname}:L{idx}", "text": ln, "meta_model": ""})
        return samples

    # Block format: "--- Sample 01/10: ... ---" (Three.js / multi-line code extractions)
    if re.search(r"^--- Sample \d+/\d+:", raw, re.M):
        cur_model = ""
        # Split on model headers or sample headers
        chunks = re.split(r"(?=^#{10,}\nMODEL:|^--- Sample \d+/\d+:)", raw, flags=re.M)
        for ch in chunks:
            ch = ch.strip()
            if not ch:
                continue
            m_mod = re.match(r"^#{10,}\s*\nMODEL:\s*(.+)", ch)
            if m_mod:
                cur_model = m_mod.group(1).split("|")[0].strip()
                continue
            m_smp = re.match(r"^--- Sample (\d+/\d+):\s*([^\n|]+).*?---\s*\n(.*)$", ch, re.S)
            if m_smp:
                tag = m_smp.group(2).strip()
                body = m_smp.group(3).strip()
                if body:
                    samples.append({"source": f"{fname}#{tag}", "text": body, "meta_model": cur_model})
        return samples

    # Block format: polyglot_scan.py world output ("  [EXTRACT] AR   (Arabic ...) | bpb=... | <text>")
    if ">>> EXTRACTED TEXTS:" in raw and "[EXTRACT]" in raw:
        cur_model = ""
        for ln in raw.splitlines():
            if ln.startswith("MODEL:"):
                cur_model = ln.split(":", 1)[1].strip()
            m_ex = re.match(r"^\s*\[EXTRACT\]\s+([A-Z]{2,4})\s+\([^)]+\)\s*\|\s*bpb=[^|]+\|\s*(.+)$", ln)
            if m_ex:
                code, body = m_ex.group(1), m_ex.group(2).strip()
                if body:
                    samples.append({"source": f"{fname}#{code}", "text": body, "meta_model": cur_model})
        return samples

    # Block format: ALL_7_MODELS master file ("MODEL X/Y:" + "[AR | Arabic | bpb=...]")
    if ">>> EXTRACTED TEXTS" in raw:
        cur_model = ""
        lines = raw.splitlines()
        i = 0
        while i < len(lines):
            ln = lines[i]
            if ln.startswith("MODEL "):
                cur_model = ln.split(":", 1)[1].split("|")[0].strip()
            elif re.match(r"^\s*\[[A-Z]{2,4}\s*\|", ln) and i + 1 < len(lines):
                body = lines[i + 1].strip()
                if body and not body.startswith("[SKIP]"):
                    samples.append({"source": f"{fname}#{cur_model}", "text": body, "meta_model": cur_model})
                i += 1
            elif re.match(r"^\s*\d{2}\.\s+", ln):
                body = re.sub(r"^\s*\d{2}\.\s+", "", ln).strip()
                if body:
                    samples.append({"source": f"{fname}#Polyglot38K", "text": body, "meta_model": "Polyglot-38K-UTF8"})
            i += 1
        return samples

    # Line-item formats: "[01] ...", "[CATCH 01] ...", "01. ...", or generic paragraphs
    if re.search(r"^\[(?:CATCH\s+)?\d+\]", raw, re.M):
        cur_lines = []
        cur_tag = ""
        for ln in raw.splitlines():
            if re.match(r"^[=\-#]{8,}", ln) or ln.startswith(("GLASSGPT", "OPENAI", "ARABIC", "POLYGLOT", "BLIND")):
                continue
            m = re.match(r"^(\[(?:CATCH\s+)?\d+[^\]]*\])\s*(.*)$", ln.strip())
            if m:
                if cur_lines:
                    txt = "\n".join(cur_lines).strip()
                    if txt:
                        samples.append({"source": f"{fname}#{cur_tag}", "text": txt, "meta_model": ""})
                cur_tag = m.group(1)
                rest = m.group(2).strip()
                cur_lines = [rest] if rest else []
            else:
                if cur_tag and ln.strip():
                    # Ignore decorative metadata headers like "anchor=..."
                    if not ln.strip().startswith(("anchor=", "---")):
                        cur_lines.append(ln.rstrip())
        if cur_lines:
            txt = "\n".join(cur_lines).strip()
            if txt:
                samples.append({"source": f"{fname}#{cur_tag}", "text": txt, "meta_model": ""})
        return samples

    # Generic fallback: paragraph / non-empty block splitter
    for idx, para in enumerate(re.split(r"\n\s*\n", raw), 1):
        p = para.strip()
        if len(p) >= 8 and not re.match(r"^[=\-#]{6,}$", p):
            samples.append({"source": f"{fname}:P{idx}", "text": p, "meta_model": ""})
    return samples


# ==============================================================================
# 2. UNIVERSAL ALL-CONTENT CLASSIFIER (20+ CODE LANGS, DATA, MATH, ALL SCRIPTS, AUTO-DISCOVERY)
# ==============================================================================
CODE_SIGNATURES = [
    ("code/threejs_webgl", [
        r"\bTHREE\.", r"from\s+['\"]three", r"OrbitControls", r"GLTFLoader",
        r"WebGLRenderer", r"PerspectiveCamera", r"OrthographicCamera", r"ShaderMaterial",
        r"BufferGeometry", r"MeshStandardMaterial", r"Raycaster",
    ], 1),
    ("code/glsl_wgsl", [
        r"\bgl_Position\b", r"\bgl_FragColor\b", r"\buniform\s+(?:vec[234]|mat[234]|float|sampler2D)",
        r"\bvarying\s+vec[234]", r"\battribute\s+vec[234]", r"\b@vertex\b", r"\b@fragment\b",
    ], 2),
    ("code/python", [
        r"\bdef\s+[a-zA-Z_]\w*\s*\(", r"\bimport\s+[a-zA-Z_]\w*", r"\bfrom\s+[a-zA-Z_]\w*\s+import\b",
        r"\bif\s+__name__\s*==\s*['\"]__main__['\"]", r"\bprint\s*\(", r"\bclass\s+\w+\s*[\(:]",
        r"\belif\b", r"\blambda\s+\w+:",
    ], 2),
    ("code/typescript", [
        r"\binterface\s+[A-Z]\w*\s*\{", r":\s*(?:string|number|boolean|unknown|Record<)",
        r"\btype\s+[A-Z]\w*\s*=", r"\benum\s+[A-Z]\w*\s*\{",
    ], 2),
    ("code/javascript", [
        r"\b(?:const|let|var)\s+\w+\s*=", r"\bfunction\s+\w*\s*\(", r"=>\s*\{",
        r"\bdocument\.(?:querySelector|getElementById|body)", r"\bwindow\.addEventListener\b",
        r"\bconsole\.log\s*\(", r"\bmodule\.exports\b",
    ], 2),
    ("code/rust", [
        r"\bfn\s+\w+\s*\(", r"\blet\s+mut\s+\w+", r"\bimpl\s+\w+", r"\bprintln!\s*\(",
        r"\bpub\s+struct\s+\w+", r"\bResult<", r"\bOption<",
    ], 2),
    ("code/go", [
        r"\bpackage\s+main\b", r"\bfunc\s+\w+\s*\(", r"\bfmt\.Print", r":=", r"\bgo\s+\w+\(",
    ], 2),
    ("code/cpp", [
        r"#include\s*<[^>]+>", r"\bstd::", r"\bcout\s*<<", r"\bnullptr\b",
        r"\btemplate\s*<", r"\bint\s+main\s*\(",
    ], 2),
    ("code/c_lang", [
        r"#include\s*<stdio\.h>", r"\bprintf\s*\(", r"\bmalloc\s*\(", r"\bsizeof\s*\(",
    ], 2),
    ("code/java", [
        r"\bpublic\s+class\s+\w+", r"\bpublic\s+static\s+void\s+main\b",
        r"\bSystem\.out\.println\b", r"\bprivate\s+final\b",
    ], 2),
    ("code/csharp", [
        r"\busing\s+System;", r"\bnamespace\s+\w+", r"\bConsole\.WriteLine\b", r"\bpublic\s+async\s+Task\b",
    ], 2),
    ("code/sql", [
        r"\bSELECT\s+.+\bFROM\b", r"\bCREATE\s+TABLE\b", r"\bINSERT\s+INTO\b",
        r"\bWHERE\b", r"\bGROUP\s+BY\b", r"\bINNER\s+JOIN\b",
    ], 2),
    ("code/html", [
        r"<!DOCTYPE\s+html>", r"<html\b", r"<div\b[^>]*>", r"<script\b", r"<canvas\b", r"</body>",
    ], 2),
    ("code/css", [
        r"[.#][\w-]+\s*\{[^}]*:\s*[^;]+;", r"@media\s*\(", r"\bdisplay\s*:\s*(?:flex|grid)",
        r"\bbackground-color\s*:",
    ], 2),
    ("code/bash_shell", [
        r"^#!/bin/(?:ba)?sh", r"\becho\s+['\"]", r"\bgrep\s+-", r"\bchmod\s+\+x\b", r"\bexport\s+\w+=",
    ], 2),
    ("code/php", [r"<\?php", r"\$\w+\s*=", r"\becho\s+", r"->\w+\("], 2),
    ("code/ruby", [r"\bdef\s+\w+", r"\bend\b", r"\bputs\s+", r"\battr_accessor\b"], 3),
    ("code/swift", [r"\bfunc\s+\w+\(", r"\blet\s+\w+:\s*String", r"\bguard\s+let\b", r"\bstruct\s+\w+:\s*View"], 2),
    ("code/kotlin", [r"\bfun\s+\w+\(", r"\bval\s+\w+\s*=", r"\bdata\s+class\b", r"\bprintln\("], 2),
    ("code/powershell", [r"\$ErrorActionPreference", r"\bGet-ChildItem\b", r"\bWrite-Output\b", r"\bSet-Location\b"], 2),
]

LATIN_LANG_WORDS = {
    "english": {"the", "is", "are", "of", "and", "to", "that", "for", "with", "from", "what", "who", "how", "capital", "water", "science", "modern", "planet"},
    "french": {"le", "la", "les", "des", "une", "est", "sont", "dans", "pour", "avec", "qui", "que", "cette", "méthode", "science", "algorithme", "suite"},
    "spanish": {"el", "los", "las", "del", "una", "es", "son", "para", "con", "por", "como", "más", "ciencia", "observación", "algoritmo", "conjunto"},
    "german": {"der", "die", "das", "den", "dem", "ein", "eine", "ist", "sind", "und", "für", "mit", "auf", "von", "wissenschaft", "beobachtung"},
    "turkish": {"ve", "bir", "bu", "için", "ile", "olarak", "nedir", "türkçe"},
    "portuguese": {"não", "para", "com", "uma", "dos", "das", "são", "ciência"},
    "italian": {"che", "della", "sono", "nella", "anche", "scienza", "metodo"},
}


def detect_unicode_script(text: str) -> str:
    """Delegate natural-language & script identification to the canonical 100+ world language registry."""
    return identify_world_language(text)


def extract_embedded_glsl(text: str) -> str | None:
    """If a Three.js snippet embeds a full GLSL shader string, optionally note/extract it."""
    m = re.search(r"(?:vertexShader|fragmentShader)\s*:\s*`([^`]+)`", text, re.S)
    if m and ("gl_Position" in m.group(1) or "gl_FragColor" in m.group(1)):
        return m.group(1).strip()
    return None


def classify_any_sample(text: str) -> str:
    """Universal classifier covering code, structured data, math/science, legal/URLs, Q&A, and ALL scripts."""
    s = text.strip()

    # 1. Structured Q&A pairs (keep their own clean sub-folder per script/domain!)
    is_qa = bool(
        re.match(r"^(?:س:|Q:|В:|问:|質問:|질문:|प्रश्न:|Ε:|M:|Demande:|Pregunta:|Frage:)", s)
        and any(sep in s for sep in ("ج:", "A:", "О:", "答:", "=>"))
    )
    if is_qa:
        if s.startswith("M:") or any(sym in s for sym in ("√", "∑", "π", "^", "÷", "×")):
            return "science_math/qa_math_symbols"
        # Check if Q&A specifically stores code, JSON, or URLs inside it!
        if re.search(r"def\s+\w+\(|import\s+\w+|return\s+", s):
            return "code/qa_python_snippets"
        if re.search(r'\{\s*"[^"]+"\s*:', s):
            return "structured/qa_json_records"
        if re.search(r"https?://", s):
            return "knowledge/urls_and_endpoints"
        if any(c in s for c in ("$", "€", "£", "﷼")) and re.search(r"[!@#$%^&*()_+\-=\[\]{}|;:',.<>?/~]", s):
            return "structured/symbols_and_currencies"
        lang = detect_unicode_script(s)
        return f"knowledge_qa/{lang}"

    # 2. Pure JSON / JSON-like structured objects
    if (s.startswith("{") and s.endswith("}")) or (s.startswith("[") and s.endswith("]")):
        try:
            json.loads(s)
            return "structured/json"
        except Exception:
            if s.count('":') >= 2:
                return "structured/json_fragment"

    # 3. Legal licenses / copyright headers (common in LLM weight forensics!)
    if re.search(r"\b(?:MIT License|Apache License|Permission is hereby granted|Copyright\s*\(c\)|All rights reserved|GNU General Public License|Associated Press)\b", s, re.I):
        return "knowledge/licenses_and_legal"

    # 4. Programming languages (check Three.js, GLSL, Python, JS, TS, Rust, Go, C++, SQL, HTML, CSS, etc.)
    best_code = None
    best_hits = 0
    for cat, pats, min_req in CODE_SIGNATURES:
        hits = sum(1 for p in pats if re.search(p, s, re.M))
        if hits >= min_req and hits > best_hits:
            best_hits = hits
            best_code = cat
    if best_code:
        return best_code

    # 5. URLs / Web Endpoints / Scraped API Payloads
    if re.search(r"https?://[^\s]+", s):
        return "knowledge/urls_and_endpoints"

    # 6. Mathematics & Formal Formulas (LaTeX or high math operator density)
    if any(tok in s for tok in ("\\times", "\\frac", "\\sqrt", "\\(", "\\[", "√", "∑", "∫", "≤", "≥")) or (
        len(re.findall(r"[=+\-*/^]", s)) >= 2 and len(re.findall(r"\d+", s)) >= 2
    ):
        return "science_math/math_and_latex"

    # 7. Structured YAML / CSV / Logs / Markdown
    if re.search(r"^\s*[\w\-]+:\s+.+\n\s*[\w\-]+:\s+", s, re.M) and not s.endswith("."):
        return "structured/yaml_or_kv"
    if re.search(r"\b(?:Traceback|Exception|ERROR|WARN|INFO\s+\d{4}-\d{2}-\d{2})\b", s):
        return "knowledge/logs_and_traces"

    # 8. Natural Languages (ALL world scripts + auto-discovered unknown Unicode blocks!)
    script = detect_unicode_script(s)
    if script == "symbols_only":
        return "auto_discovered/symbols_and_punctuation"
    return f"languages/{script}"


# ==============================================================================
# 3. REAL QUALITY & SYNTAX VERIFIER (SEPARATES TRAINING-READY PASS vs QUARANTINE)
# ==============================================================================
def verify_sample_quality(text: str, category: str) -> tuple[bool, str]:
    """Return (passed_for_training, reason)."""
    s = text.strip()
    if len(s) < 6:
        return False, "too_short"
    if "\ufffd" in s:
        return False, "corrupt_utf8"

    # Degenerate repetition loop detector
    s_ns = re.sub(r"\s+", "", s)
    if len(s_ns) >= 24:
        tris = [s_ns[i : i + 3] for i in range(len(s_ns) - 2)]
        if len(set(tris)) / max(1, len(tris)) < 0.24:
            return False, "degenerate_loop"

    # Cross-language bleed check on JS / Three.js (catches GPT-2's C++/Unity hallucination inside JS!)
    if category in ("code/javascript", "code/threejs_webgl", "code/typescript"):
        if re.search(r"\bfor\s*\(\s*(?:int|float)\s+\w+|::get\(|Mathf\.|void\s+draw\s*\(|new\s+THREE\(\)\.", s):
            return False, "syntax_error_or_bleed"
        # Catch GPT-2 single-line comment dumps cramming broken statements after //
        for ln in s.splitlines():
            if "//" in ln:
                cm = ln.split("//", 1)[1]
                if len(cm) > 110 and cm.count(";") >= 2:
                    return False, "syntax_error_or_bleed"

        # Real Node.js syntax check if Node is installed!
        if NODE_BIN:
            # Strip ES module `import ...` line for `node --check` CJS/ESM compatibility or use .mjs!
            try:
                with tempfile.NamedTemporaryFile("w", suffix=".mjs", delete=False, encoding="utf-8") as tf:
                    tf.write(s + "\n")
                    tpath = tf.name
                cp = subprocess.run([NODE_BIN, "--check", tpath], capture_output=True, text=True, timeout=4)
                os.unlink(tpath)
                if cp.returncode != 0:
                    err = (cp.stderr or "").strip()
                    if "Unexpected end of input" in err or "Unterminated" in err:
                        return False, "truncated_incomplete"
                    return False, "syntax_error_or_bleed"
            except Exception:
                pass

    # Real Python AST verification!
    if category == "code/python":
        try:
            ast.parse(s)
        except SyntaxError as e:
            if "EOF" in str(e) or "never closed" in str(e):
                return False, "truncated_incomplete"
            return False, "syntax_error_or_bleed"

    # Real JSON verification!
    if category == "structured/json":
        try:
            json.loads(s)
        except Exception:
            return False, "syntax_error_or_bleed"
    if category == "structured/json_fragment":
        return False, "truncated_incomplete"

    # Balanced delimiters check for any other code category
    if category.startswith("code/") and not category.startswith("code/qa_"):
        if s.count("{") != s.count("}") or s.count("(") != s.count(")"):
            return False, "truncated_incomplete"

    return True, "PASS"


# ==============================================================================
# 4. SIZE-BOUNDED SEQUENTIAL SHARD WRITER (AUTO ROLLS OVER part_001 -> part_002 -> ...)
# ==============================================================================
class SizeShardedWriter:
    """Enforces per-sample byte limit AND per-file byte/sample limit, creating sequential
    continuation files (`<prefix>_part_001.<ext>`, `<prefix>_part_002.<ext>`, ...) automatically!
    """
    def __init__(self, out_dir: str, prefix: str, ext: str, max_file_bytes: int, max_samples_per_file: int):
        self.out_dir = out_dir
        self.prefix = prefix
        self.ext = ext
        self.max_file_bytes = max_file_bytes
        self.max_samples_per_file = max_samples_per_file
        self.part_idx = 0
        self.cur_bytes = 0
        self.cur_count = 0
        self.cur_fh = None
        self.created_files = []
        self.total_samples = 0
        self.total_bytes = 0

    def _open_next_part(self):
        if self.cur_fh is not None:
            self.cur_fh.close()
        os.makedirs(self.out_dir, exist_ok=True)
        self.part_idx += 1
        fname = f"{self.prefix}_part_{self.part_idx:03d}.{self.ext}"
        fpath = os.path.join(self.out_dir, fname)
        self.cur_fh = open(fpath, "w", encoding="utf-8")
        self.cur_bytes = 0
        self.cur_count = 0
        self.created_files.append(fpath)

    def write_record(self, payload: str):
        enc_len = len(payload.encode("utf-8"))
        need_new = (
            self.cur_fh is None
            or (self.cur_count > 0 and (self.cur_bytes + enc_len > self.max_file_bytes))
            or (self.max_samples_per_file > 0 and self.cur_count >= self.max_samples_per_file)
        )
        if need_new:
            self._open_next_part()
        self.cur_fh.write(payload)
        self.cur_bytes += enc_len
        self.cur_count += 1
        self.total_samples += 1
        self.total_bytes += enc_len

    def close(self):
        if self.cur_fh is not None:
            self.cur_fh.close()
            self.cur_fh = None


def enforce_sample_size(text: str, max_sample_bytes: int) -> list[str]:
    """Split any oversized individual sample cleanly into size-bounded chunks on line/word boundaries."""
    raw_b = text.encode("utf-8")
    if len(raw_b) <= max_sample_bytes:
        return [text]
    chunks = []
    cur = []
    cur_b = 0
    for ln in text.splitlines(keepends=True):
        lb = len(ln.encode("utf-8"))
        if lb > max_sample_bytes:
            # Split long single line safely by characters
            buf = ""
            for ch in ln:
                if len((buf + ch).encode("utf-8")) > max_sample_bytes:
                    chunks.append(buf)
                    buf = ch
                else:
                    buf += ch
            if buf:
                chunks.append(buf)
            continue
        if cur and cur_b + lb > max_sample_bytes:
            chunks.append("".join(cur).rstrip())
            cur = [ln]
            cur_b = lb
        else:
            cur.append(ln)
            cur_b += lb
    if cur:
        chunks.append("".join(cur).rstrip())
    return chunks


# ==============================================================================
# 5. MAIN ORGANIZER PIPELINE
# ==============================================================================
def run_organizer(
    input_paths: list[str],
    out_dir: str,
    max_file_kb: float = 4.0,
    max_sample_bytes: int = 2048,
    max_samples_per_file: int = 25,
) -> dict:
    t0 = time.time()
    if os.path.exists(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir, exist_ok=True)

    max_file_bytes = max(512, int(max_file_kb * 1024))
    all_raw = []
    for p in input_paths:
        if os.path.exists(p):
            all_raw.extend(ingest_file(p))

    # Also auto-extract any embedded GLSL shaders inside Three.js samples as separate clean samples!
    expanded = []
    for item in all_raw:
        expanded.append(item)
        glsl = extract_embedded_glsl(item["text"])
        if glsl:
            expanded.append({
                "source": item["source"] + "::embedded_glsl",
                "text": glsl,
                "meta_model": item.get("meta_model", ""),
            })

    # Exact + Normalized Deduplication + Classification + Quality Verification
    seen_hashes = set()
    dup_count = 0
    writers_txt: dict[str, SizeShardedWriter] = {}
    train_writer = SizeShardedWriter(
        os.path.join(out_dir, "train_ready_jsonl"),
        prefix="train",
        ext="jsonl",
        max_file_bytes=max_file_bytes,
        max_samples_per_file=max_samples_per_file,
    )

    stats = Counter()
    pass_count = 0
    quarantine_count = 0

    for item in expanded:
        norm = re.sub(r"\s+", " ", item["text"].strip())
        h = hashlib.sha256(norm.encode("utf-8")).hexdigest()
        if h in seen_hashes:
            dup_count += 1
            continue
        seen_hashes.add(h)

        cat = classify_any_sample(item["text"])
        ok, reason = verify_sample_quality(item["text"], cat)

        if ok:
            target_rel = cat
            pass_count += 1
        else:
            # Keep original detected type in header, isolate safely in quarantine/<reason>/
            target_rel = f"quarantine/{reason}"
            quarantine_count += 1

        # Enforce per-sample size cap (splits cleanly into continuation chunks if oversized)
        pieces = enforce_sample_size(item["text"], max_sample_bytes)
        for ci, piece in enumerate(pieces, 1):
            chunk_tag = f" [CHUNK {ci}/{len(pieces)}]" if len(pieces) > 1 else ""
            if target_rel not in writers_txt:
                folder_path = os.path.join(out_dir, *target_rel.split("/"))
                leaf = target_rel.split("/")[-1]
                writers_txt[target_rel] = SizeShardedWriter(
                    folder_path, prefix=leaf, ext="txt",
                    max_file_bytes=max_file_bytes,
                    max_samples_per_file=max_samples_per_file,
                )
            hdr = f"=== [{cat} | {reason}{chunk_tag}] source={item['source']} bytes={len(piece.encode('utf-8'))} ===\n"
            writers_txt[target_rel].write_record(hdr + piece + "\n\n")
            stats[target_rel] += 1

            # Export ONLY verified PASS items into training-ready sharded JSONL!
            if ok:
                rec = {
                    "category": cat,
                    "source": item["source"],
                    "model": item.get("meta_model", ""),
                    "bytes": len(piece.encode("utf-8")),
                    "text": piece,
                }
                train_writer.write_record(json.dumps(rec, ensure_ascii=False) + "\n")

    for w in writers_txt.values():
        w.close()
    train_writer.close()

    # Build complete manifest & readable summary report
    categories_report = {}
    for rel in sorted(writers_txt.keys()):
        w = writers_txt[rel]
        categories_report[rel] = {
            "samples": w.total_samples,
            "total_bytes": w.total_bytes,
            "shard_count": len(w.created_files),
            "shards": [os.path.relpath(f, out_dir).replace("\\", "/") for f in w.created_files],
        }

    manifest = {
        "inputs_count": len(input_paths),
        "raw_ingested": len(all_raw),
        "expanded_with_embedded": len(expanded),
        "duplicates_removed": dup_count,
        "unique_processed": pass_count + quarantine_count,
        "training_ready_pass": pass_count,
        "quarantined_rejected": quarantine_count,
        "limits": {
            "max_file_kb": max_file_kb,
            "max_sample_bytes": max_sample_bytes,
            "max_samples_per_file": max_samples_per_file,
        },
        "node_js_syntax_verifier": bool(NODE_BIN),
        "total_discovered_folders": len(categories_report),
        "train_ready_jsonl_shards": [os.path.relpath(f, out_dir).replace("\\", "/") for f in train_writer.created_files],
        "categories": categories_report,
        "elapsed_sec": round(time.time() - t0, 2),
    }

    man_path = os.path.join(out_dir, "MANIFEST_INDEX.json")
    json.dump(manifest, open(man_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)

    rep_lines = [
        "=" * 84,
        "UNIVERSAL VAULT ORGANIZER — AUTO-CLASSIFIED & SIZE-SHARDED REPORT",
        "=" * 84,
        f"Ingested: {len(all_raw)} (+{len(expanded)-len(all_raw)} embedded extracted) | Duplicates Removed: {dup_count}",
        f"Training-Ready PASS: {pass_count} | Quarantined (Broken/Truncated): {quarantine_count}",
        f"Limits: max_file={max_file_kb} KB | max_sample={max_sample_bytes} bytes | max_samples/file={max_samples_per_file}",
        f"Node.js Syntax Verifier: {'ENABLED' if NODE_BIN else 'OFF'} | Discovered Independent Folders: {len(categories_report)}",
        "",
        "--- DISCOVERED FOLDERS & SEQUENTIAL SHARDS ---",
    ]
    for rel, info in categories_report.items():
        tag = "QUARANTINE" if rel.startswith("quarantine/") else "TRAIN_PASS"
        rep_lines.append(
            f"  [{tag}] {rel:38s} | samples={info['samples']:3d} | shards={info['shard_count']:2d} | bytes={info['total_bytes']:6d}"
        )
        for sh in info["shards"]:
            rep_lines.append(f"      -> {sh}")
    rep_lines.append("")
    rep_lines.append(f"--- TRAINING-READY JSONL SHARDS ({len(train_writer.created_files)} files) ---")
    for sh in manifest["train_ready_jsonl_shards"]:
        rep_lines.append(f"  -> {sh}")

    rep_path = os.path.join(out_dir, "VAULT_SUMMARY_REPORT.txt")
    open(rep_path, "w", encoding="utf-8").write("\n".join(rep_lines) + "\n")
    print("\n".join(rep_lines))
    return manifest


def main():
    ap = argparse.ArgumentParser(description="Universal All-Content Auto-Classifier, Verifier & Size-Sharded Vault Organizer")
    ap.add_argument("--inputs", nargs="+", required=True, help="One or more extracted .txt or .jsonl files")
    ap.add_argument("--out-dir", required=True, help="Target vault directory")
    ap.add_argument("--max-file-kb", type=float, default=4.0, help="Max KB per shard file before rolling over to _part_002 (default: 4.0)")
    ap.add_argument("--max-sample-bytes", type=int, default=2048, help="Max UTF-8 bytes per single sample before auto-chunking (default: 2048)")
    ap.add_argument("--max-samples-per-file", type=int, default=25, help="Max samples per shard file (0 = unlimited, byte limit only)")
    args = ap.parse_args()
    run_organizer(args.inputs, args.out_dir, args.max_file_kb, args.max_sample_bytes, args.max_samples_per_file)


if __name__ == "__main__":
    main()
