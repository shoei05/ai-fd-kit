# -*- coding: utf-8 -*-
"""面談シミュレーターの絵を Gemini の画像生成で作り、WebP にする。参照画像は禁煙外来シミュレーター（自作）の絵。
使い方: python3 build_images.py 参照画像フォルダ [--force]"""
import base64, concurrent.futures as cf, io, json, os, sys, time, urllib.request
from PIL import Image
IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mendan", "img")
MODEL = "gemini-2.5-flash-image"
REF = sys.argv[1]
STYLE = "Clean Japanese medical-education picture-book illustration in exactly the same style as the reference image: gentle dark-brown linework, soft pastel flat shading, warm friendly proportions. No text, no letters, no numbers anywhere."
SORA = "Nekokawa Sora, a young adult cream-and-ginger tabby cat medical student, slim, gender-neutral look, wearing navy-blue scrubs under a short white student coat, with a small blank name badge (no readable text). No glasses, no stethoscope."
TEACHER = "The white cat teacher with round black glasses, wearing a white medical coat over a mint shirt with a pink bow tie, exactly like the white cat in the reference image, without a stethoscope"
def part(p):
    b = io.BytesIO(); Image.open(p).convert("RGB").save(b, "PNG"); return {"inlineData": {"mimeType": "image/png", "data": base64.b64encode(b.getvalue()).decode()}}
def face(e): return f"Bust portrait of a single character on a pure solid white background (#FFFFFF). {SORA} Expression: {e} {STYLE} Square 1:1 composition, centered."
P, T = "patient_neutral.webp", "title.webp"
SPECS = [
 ("patient_neutral.webp", (512, 512), [P], face("nervous and slightly worried, holding the strap of a shoulder bag with both paws.")),
 ("patient_thinking.webp", (512, 512), ["@patient_neutral.webp"], face("thoughtful, eyes looking slightly down to the side, one paw near the chin.") + " Keep the character identical to the reference."),
 ("patient_hopeful.webp", (512, 512), ["@patient_neutral.webp"], face("relieved, relaxed shoulders, small warm smile, bright calm eyes.") + " Keep the character identical to the reference."),
 ("patient_defensive.webp", (512, 512), ["@patient_neutral.webp"], face("clearly upset and defensive: angry-sad furrowed eyebrows, eyes half-closed and looking away to the side, mouth turned down, body turned slightly away, both arms crossed tightly over a black bag held against the chest, ears lowered.") + " Keep the character identical to the reference."),
 ("title.webp", (960, 480), [T, "@patient_neutral.webp"], f"Wide 2:1 scene in a small quiet university faculty office with bookshelves. On the left {TEACHER} sits at a low round table with a printed report (blank lines only) in front, leaning slightly forward and listening. On the right sits {SORA} looking nervous. Soft warm daylight, calm pastel lavender and cream palette. {STYLE}"),
 ("end_good.webp", (960, 480), [T, "@patient_neutral.webp"], f"Wide 2:1 scene. {TEACHER} and {SORA} walk side by side along a bright hospital corridor toward an office counter, the student looking relieved with a small smile, holding a notebook. {STYLE}"),
 ("end_neutral.webp", (960, 480), [T, "@patient_neutral.webp"], f"Wide 2:1 scene. {SORA} stands at the doorway of a faculty office, looking back over the shoulder with an uncertain, pensive face, one paw on the door. {STYLE}"),
 ("end_poor.webp", (960, 480), [T, "@patient_neutral.webp"], f"Wide 2:1 scene. {SORA} walks away alone down a corridor in the evening with shoulders hunched, head bowed, hugging a bag. {STYLE}"),
]
def gen(sp):
    f, (tw, th), refs, prompt = sp
    parts = [part(os.path.join(IMG, r[1:]) if r[0] == "@" else os.path.join(REF, r)) for r in refs] + [{"text": prompt}]
    body = {"contents": [{"parts": parts}], "generationConfig": {"responseModalities": ["IMAGE", "TEXT"], "imageConfig": {"aspectRatio": "1:1" if tw == th else "21:9" if tw / th > 2.2 else "16:9"}}}
    for i in range(4):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent", data=json.dumps(body).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": os.environ.get("GEMINI_API_KEY") or os.environ["GOOGLE_API_KEY"]}), timeout=180))
            for p in r["candidates"][0]["content"]["parts"]:
                if "inlineData" in p:
                    im = Image.open(io.BytesIO(base64.b64decode(p["inlineData"]["data"]))).convert("RGB"); w, h = im.size
                    if w / h > tw / th: n = int(h * tw / th); im = im.crop(((w - n) // 2, 0, (w - n) // 2 + n, h))
                    else: n = int(w * th / tw); im = im.crop((0, (h - n) // 2, w, (h - n) // 2 + n))
                    im.resize((tw, th), Image.LANCZOS).save(os.path.join(IMG, f), "WEBP", quality=88); return f
            raise RuntimeError("no image")
        except Exception as e: print("retry", f, e, file=sys.stderr); time.sleep(5 * (i + 1))
    raise RuntimeError(f)
todo = [s for s in SPECS if "--force" in sys.argv or not os.path.exists(os.path.join(IMG, s[0]))]
for s in [s for s in todo if s[0] == P]: print("ok", gen(s), flush=True)
with cf.ThreadPoolExecutor(4) as ex:
    for f in ex.map(gen, [s for s in todo if s[0] != P]): print("ok", f, flush=True)
Image.open(os.path.join(IMG, P)).convert("RGBA").resize((192, 192), Image.LANCZOS).save(os.path.join(IMG, "favicon.png"))
