# -*- coding: utf-8 -*-
"""scenario.json から音声（audio/*.mp3）を Gemini 3.8 Flash TTS で合成する。

使い方
    python3 build_audio.py --plan              # 何を作るかを表示する（通信なし）
    python3 build_audio.py                     # 指紋が変わったもの、まだないものを合成する
    python3 build_audio.py --force n5b.mp3 ... # 指定した音声を作り直す
"""
import base64, concurrent.futures as cf, hashlib, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.error, urllib.request, wave

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mendan")
OUT = os.path.join(HERE, "audio")
MANIFEST = os.path.join(OUT, "manifest.json")
MODEL = "gemini-3.8-flash-tts"
VOICE = {
    "patient": os.environ.get("PATIENT_VOICE", "Leda"),
    "doctor":  os.environ.get("DOCTOR_VOICE", "Sulafat"),
    "coach":   os.environ.get("COACH_VOICE", "Sadaltager"),
}
LOUDNESS = "loudnorm=I=-19:TP=-2.5:LRA=11"
TAG_BY_STATE = {
    "a": "honest, a little nervous",
    "b": "hesitant, quiet",
    "c": "low voice, withdrawing",
}
TAG_FIXED = {
    "n1": "nervous, quiet",
    "n2c": "surprised, slightly defensive",
    "n4b": "close to tears",
    "end_good": "",
    "n5a": "",
    "end_neutral": "quiet, reserved",
    "end_poor": "low voice, distant",
}
READ = [
    ("TEQSA", "テクサ"),
]
# 頭の「…」で「あー」「うーん」などが入る音声がある場合はここに追加して再合成する
NO_LEAD_ELLIPSIS = set()

def tag_for(nid):
    return TAG_FIXED[nid] if nid in TAG_FIXED else TAG_BY_STATE.get(nid[-1], "")

def key():
    k = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if k:
        return k
    p = os.path.expanduser("~/.config/gemini/api_key")
    return open(p).read().strip() if os.path.exists(p) else None

def clean(t):
    t = re.sub(r"（[^）]*）", "", t).strip()
    for a, b in READ:
        t = t.replace(a, b)
    return t

def fingerprint(voice, text):
    return hashlib.sha1((voice + "|" + text).encode()).hexdigest()[:12]

def md5_of(path):
    return hashlib.md5(open(path, "rb").read()).hexdigest()

def jobs(S, variant_key="patient_variants"):
    for nid, n in S["nodes"].items():
        yield f"{nid}.mp3", "patient", n["patient"], tag_for(nid)
        for i, c in enumerate(n.get("choices", [])):
            yield f"{nid}_c{i}.mp3", "doctor", c["label"], ""
        for i, v in enumerate(n.get(variant_key, [])):
            yield f"{nid}_v{i}.mp3", "patient", v["text"], tag_for(nid)
    if S.get("closing"):
        yield "closing_doctor.mp3", "doctor", S["closing"]["doctor"], ""
        yield "closing_patient.mp3", "patient", S["closing"]["patient"], "quiet"
    for k, v in S["feedback_voice"].items():
        yield f"feedback_{k}.mp3", "coach", v, ""

def plan(S):
    out = {}
    for f, sp, script, tag in jobs(S):
        body = clean(script)
        if f in NO_LEAD_ELLIPSIS:
            body = body.lstrip("…")
        tts = (f"[{tag}] " if tag else "") + body
        out[f] = {"speaker": sp, "voice": VOICE[sp], "script": script, "tts_text": tts, "fp": fingerprint(VOICE[sp], tts)}
    return out

def load_manifest():
    return json.load(open(MANIFEST, encoding="utf-8")) if os.path.exists(MANIFEST) else {}

def write_manifest(man):
    os.makedirs(OUT, exist_ok=True)
    json.dump(dict(sorted(man.items())), open(MANIFEST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

def synth(text, voice, k):
    body = {
        "contents": [{"parts": [{"text": text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}},
        },
    }
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    for i in range(5):
        try:
            req = urllib.request.Request(
                url, data=json.dumps(body).encode(),
                headers={"Content-Type": "application/json", "x-goog-api-key": k},
            )
            r = json.load(urllib.request.urlopen(req, timeout=300))
            return base64.b64decode(r["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
        except urllib.error.HTTPError as e:
            print("retry", e.code, e.read()[:200], file=sys.stderr)
        except Exception as e:
            print("retry", e, file=sys.stderr)
        time.sleep(8 * (i + 1))
    raise RuntimeError("TTS failed: " + text[:30])

def save(data, mp3):
    raw = tempfile.mktemp(suffix=".in.wav")
    wav = tempfile.mktemp(suffix=".wav")
    if data[:4] == b"RIFF":
        open(raw, "wb").write(data)
        r = wave.open(raw, "rb")
        ch, sw, fr, frames = r.getnchannels(), r.getsampwidth(), r.getframerate(), r.readframes(r.getnframes())
        r.close()
        os.remove(raw)
    else:
        ch, sw, fr, frames = 1, 2, 24000, data
    w = wave.open(wav, "wb")
    w.setnchannels(ch); w.setsampwidth(sw); w.setframerate(fr); w.writeframes(frames); w.close()
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-af", LOUDNESS, "-ac", "1", "-ar", "24000", "-b:a", "96k", mp3],
        check=True,
    )
    os.remove(wav)

def main(argv):
    S = json.load(open(os.path.join(HERE, "scenario.json"), encoding="utf-8"))
    os.makedirs(OUT, exist_ok=True)
    P = plan(S)
    man = load_manifest()
    force = set()
    if "--force" in argv:
        force = {a if a.endswith(".mp3") else a + ".mp3" for a in argv[argv.index("--force") + 1:] if not a.startswith("--")}

    for f in sorted(os.listdir(OUT)):
        if f.endswith(".mp3") and f not in P:
            os.remove(os.path.join(OUT, f)); man.pop(f, None); print("removed", f)
    for f in [f for f in man if f not in P]:
        man.pop(f)

    def needs(f, p):
        path = os.path.join(OUT, f)
        if f in force:
            return True
        m = man.get(f)
        return not os.path.exists(path) or not m or m.get("fp") != p["fp"] or m.get("md5") != md5_of(path)

    todo = [f for f, p in P.items() if needs(f, p)]
    uniq = {}
    for f in todo:
        uniq.setdefault((P[f]["voice"], P[f]["tts_text"]), []).append(f)
    by_speaker = {sp: sum(1 for f in todo if P[f]["speaker"] == sp) for sp in VOICE}
    print(f"{len(P)} files in script, {len(P) - len(todo)} ready, {len(todo)} to build ({by_speaker}), {len(uniq)} unique texts")
    if "--plan" in argv or not todo:
        return 0
    k = key()
    if not k:
        print("API キーが見つかりません（GEMINI_API_KEY / GOOGLE_API_KEY / ~/.config/gemini/api_key）。")
        return 2

    def run(item):
        (voice, text), files = item
        data = synth(text, voice, k)
        first = os.path.join(OUT, files[0])
        save(data, first)
        for f in files[1:]:
            shutil.copyfile(first, os.path.join(OUT, f))
        return files

    with cf.ThreadPoolExecutor(4) as ex:
        for files in ex.map(run, uniq.items()):
            for f in files:
                p = P[f]
                man[f] = {
                    "fp": p["fp"], "md5": md5_of(os.path.join(OUT, f)),
                    "voice": p["voice"], "speaker": p["speaker"],
                    "text": p["tts_text"], "built": time.strftime("%Y-%m-%dT%H:%M:%S"),
                }
            print("ok", ",".join(files), flush=True)
            write_manifest(man)
    write_manifest(man)
    print("done:", len(man), "/", len(P))
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
