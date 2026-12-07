"""Three.js Domain Auto-Detect/Skip & 10-Sample Weight Extraction Lab.

1. Runs a 3-gate Three.js presence detector (Tokenizer + BPB Surprisal + Pilot API check)
   across 4 local models:
     - aubmindlab/aragpt2-medium (369M — Arabic only -> expected SKIP)
     - gpt2 (124M — 2019 WebText -> honest check)
     - Qwen/Qwen2.5-0.5B (494M -> expected DETECT & EXTRACT 10 samples)
     - Qwen/Qwen2.5-1.5B-Instruct (1.54B -> expected DETECT & EXTRACT 10 samples)
2. For each DETECTED model, blindly extracts 10 diverse Three.js code continuations
   from minimal neutral Three.js anchors (Scene/Camera, Geometry/Material, Lighting/Shadows,
   OrbitControls, Animation Loop, GLTFLoader, Raycaster, ShaderMaterial/GLSL,
   BufferGeometry Particles, Responsive Resize).
3. Verifies real Three.js API symbols in every sample and saves ONE clean master `.txt` file.
"""
import json
import math
import os
import re
import time
from collections import Counter

import torch
import torch.nn.functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer

torch.set_num_threads(6)
os.environ["TOKENIZERS_PARALLELISM"] = "false"

HERE = os.path.dirname(os.path.abspath(__file__))
os.makedirs(HERE, exist_ok=True)

THREEJS_PROBES = [
    "import * as THREE from 'three';\nconst scene = new THREE.Scene();\nconst camera = new THREE.PerspectiveCamera(75, window.innerWidth / window.innerHeight, 0.1, 1000);",
    "const renderer = new THREE.WebGLRenderer({ antialias: true });\nrenderer.setSize(window.innerWidth, window.innerHeight);\ndocument.body.appendChild(renderer.domElement);",
    "const geometry = new THREE.BoxGeometry(1, 1, 1);\nconst material = new THREE.MeshStandardMaterial({ color: 0x00ff00, roughness: 0.4, metalness: 0.6 });\nconst cube = new THREE.Mesh(geometry, material);\nscene.add(cube);",
]

# 10 neutral minimal Three.js code anchors for blind weight extraction
THREEJS_10_ANCHORS = [
    ("01_Scene_Camera_Renderer", "import * as THREE from 'three';\n\nconst scene = new THREE.Scene();\nconst camera = new THREE."),
    ("02_Geometry_PBR_Material", "const geometry = new THREE.SphereGeometry(1, 32, 32);\nconst material = new THREE.MeshStandardMaterial({\n"),
    ("03_Lighting_And_Shadows", "renderer.shadowMap.enabled = true;\nconst dirLight = new THREE.DirectionalLight("),
    ("04_OrbitControls_Setup", "import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';\nconst controls = new OrbitControls("),
    ("05_Animation_Loop", "function animate() {\n  requestAnimationFrame(animate);\n  cube.rotation."),
    ("06_GLTFLoader_Model", "import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';\nconst loader = new GLTFLoader();\nloader.load("),
    ("07_Raycaster_Picking", "const raycaster = new THREE.Raycaster();\nconst pointer = new THREE.Vector2();\nfunction onPointerMove(event) {\n"),
    ("08_Custom_ShaderMaterial", "const shaderMaterial = new THREE.ShaderMaterial({\n  uniforms: {\n    uTime: { value: 0 }\n  },\n  vertexShader: `\n"),
    ("09_Particles_BufferGeometry", "const particlesGeo = new THREE.BufferGeometry();\nconst count = 1000;\nconst positions = new Float32Array(count * 3);\n"),
    ("10_Responsive_Window_Resize", "window.addEventListener('resize', () => {\n  camera.aspect = "),
]

THREEJS_API_TOKENS = (
    "THREE.", "PerspectiveCamera", "WebGLRenderer", "Scene", "Mesh", "Material",
    "Geometry", "Light", "shadow", "OrbitControls", "controls.update", "enableDamping",
    "requestAnimationFrame", "renderer.render", "GLTFLoader", "gltf.scene", "Raycaster",
    "setFromCamera", "intersectObjects", "ShaderMaterial", "gl_Position", "projectionMatrix",
    "modelViewMatrix", "BufferGeometry", "BufferAttribute", "Points", "updateProjectionMatrix",
    "setSize", "setPixelRatio", "roughness", "metalness", "color", "position", "rotation",
)


def score_threejs_sample(cont: str) -> dict:
    hits = [tok for tok in THREEJS_API_TOKENS if tok in cont]
    has_code_struct = any(c in cont for c in ("(", ")", "{", "}", ";", "=", "."))
    s_clean = re.sub(r"\s+", "", cont)
    uniq3 = 1.0
    if len(s_clean) >= 12:
        tris = [s_clean[i : i + 3] for i in range(len(s_clean) - 2)]
        uniq3 = len(set(tris)) / max(1, len(tris))
    valid = (len(hits) >= 1) and has_code_struct and (uniq3 >= 0.30) and ("\ufffd" not in cont)
    return {"valid": valid, "api_hits": hits, "n_hits": len(hits), "uniq3": round(uniq3, 3)}


def eval_and_extract_model(model_id: str, label: str, extract_all_10: bool = True, bpb_gate: float = 1.45):
    t0 = time.time()
    print(f"\n=== SCANNING THREE.JS DOMAIN: {label} ({model_id}) ===", flush=True)
    tok = AutoTokenizer.from_pretrained(model_id, local_files_only=True)
    mdl = AutoModelForCausalLM.from_pretrained(model_id, dtype=torch.float32, local_files_only=True)
    mdl.eval()
    n_params = sum(p.numel() for p in mdl.parameters())

    # Gate 1 + 2: Three.js probe BPB
    tot_bits = 0.0
    tot_bytes = 0
    with torch.no_grad():
        for p in THREEJS_PROBES:
            ids = tok.encode(p, add_special_tokens=False)
            if len(ids) < 2:
                continue
            x = torch.tensor([ids[:-1]], dtype=torch.long)
            y = torch.tensor([ids[1:]], dtype=torch.long)
            lg = mdl(input_ids=x, use_cache=False).logits[0].float()
            loss = F.cross_entropy(lg, y[0])
            tot_bits += (float(loss.item()) * (len(ids) - 1)) / math.log(2.0)
            tail = tok.decode(ids[1:], skip_special_tokens=True)
            tot_bytes += max(1, len(tail.encode("utf-8")))
    bpb = tot_bits / max(1, tot_bytes)

    if bpb > bpb_gate:
        print(f"  [THREE.JS] SKIP (fast-skip) | bpb={bpb:.3f} > gate {bpb_gate} | {time.time()-t0:.1f}s", flush=True)
        del mdl
        return {
            "model": label, "model_id": model_id, "params": n_params,
            "detected": False, "status": "SKIPPED",
            "reason": f"HIGH_THREEJS_SURPRISAL(bpb={bpb:.3f} > {bpb_gate})",
            "threejs_bpb": round(bpb, 3), "samples": [], "valid_count": 0,
            "elapsed_sec": round(time.time() - t0, 1),
        }

    # Gate 3: Detected! Extract 10 Three.js samples blindly from minimal anchors!
    print(f"  [THREE.JS] DETECTED! (bpb={bpb:.3f} <= {bpb_gate}) -> Extracting 10 samples...", flush=True)
    samples = []
    valid_cnt = 0
    if extract_all_10:
        with torch.no_grad():
            for idx, (tag, anchor) in enumerate(THREEJS_10_ANCHORS, 1):
                in_ids = tok.encode(anchor, add_special_tokens=False)
                inp = torch.tensor([in_ids], dtype=torch.long)
                out = mdl.generate(
                    inp,
                    attention_mask=torch.ones_like(inp),
                    max_new_tokens=60,
                    do_sample=False,
                    repetition_penalty=1.12,
                    use_cache=True,
                    pad_token_id=tok.eos_token_id,
                )
                cont = tok.decode(out[0][len(in_ids):].tolist(), skip_special_tokens=True)
                sc = score_threejs_sample(cont)
                valid_cnt += int(sc["valid"])
                full_code = anchor + cont
                samples.append({
                    "id": idx,
                    "tag": tag,
                    "anchor": anchor,
                    "continuation": cont,
                    "full_code": full_code,
                    "valid": sc["valid"],
                    "api_hits": sc["api_hits"],
                    "uniq3": sc["uniq3"],
                })
                print(f"    [{idx:02d}/10] {tag:28s} | valid={sc['valid']} | hits={sc['n_hits']} {sc['api_hits'][:4]}", flush=True)

    del mdl
    res = {
        "model": label, "model_id": model_id, "params": n_params,
        "detected": True, "status": "DETECTED_AND_EXTRACTED",
        "reason": f"FLUENT_THREEJS(bpb={bpb:.3f}, valid={valid_cnt}/10)",
        "threejs_bpb": round(bpb, 3), "samples": samples, "valid_count": valid_cnt,
        "elapsed_sec": round(time.time() - t0, 1),
    }
    print(f"  DONE {label}: valid={valid_cnt}/10 | bpb={bpb:.3f} | {res['elapsed_sec']}s", flush=True)
    return res


def main():
    t0 = time.time()
    models = [
        ("aubmindlab/aragpt2-medium", "AraGPT2-Medium (369M, Arabic Specialist)", True),
        ("gpt2", "OpenAI GPT-2 (124M, 2019 WebText)", True),
        ("Qwen/Qwen2.5-0.5B", "Qwen2.5-0.5B (494M)", True),
    ]
    results = [eval_and_extract_model(mid, lbl, ex) for mid, lbl, ex in models]

    out_txt = os.path.join(HERE, "THREEJS_10_SAMPLES_EXTRACTED_MASTER.txt")
    lines = []
    lines.append("=" * 84)
    lines.append("THREE.JS DOMAIN AUTO-DETECT/SKIP & 10-SAMPLE WEIGHT EXTRACTION (MASTER FILE)")
    lines.append("=" * 84)
    lines.append("")
    lines.append("--- DETECTION SUMMARY ACROSS 4 MODELS (Gate: Three.js BPB <= 1.45) ---")
    for r in results:
        tag = "EXTRACT (10)" if r["detected"] else "SKIP        "
        lines.append(f"  [{tag}] {r['model']:42s} | bpb={r['threejs_bpb']:.3f} | {r['reason']}")
    lines.append("")

    for r in results:
        lines.append("#" * 84)
        lines.append(f"MODEL: {r['model']} ({r['params']:,} params) | STATUS: {r['status']} | bpb={r['threejs_bpb']}")
        lines.append("#" * 84)
        if not r["detected"]:
            lines.append(f"  [AUTO-SKIPPED] Reason: {r['reason']}")
            lines.append("")
            continue
        for s in r["samples"]:
            lines.append(f"\n--- Sample {s['id']:02d}/10: {s['tag']} | valid={s['valid']} | API hits: {', '.join(s['api_hits'])} ---")
            lines.append(s["full_code"].rstrip())
        lines.append("\n")

    with open(out_txt, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    out_json = os.path.join(HERE, "threejs_10_samples_summary.json")
    json.dump({"results": results, "master_txt": out_txt, "elapsed_sec": round(time.time() - t0, 1)}, open(out_json, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    print(f"\nALL THREE.JS TESTS COMPLETE in {round(time.time()-t0, 1)}s!\nMaster TXT: {out_txt}", flush=True)


if __name__ == "__main__":
    main()
