# -*- coding: utf-8 -*-
"""audio/ の音声すべてを Gemini 3.8 Flash で聞き取り、台本の文と照合する。
ずれたものは build_audio.py --force で作り直し、最大 2 回まで繰り返す。結果は audio_check_report.md に残す。
"""
import base64, concurrent.futures as cf, json, os, re, subprocess, sys, time, urllib.request

TOOLS = os.path.dirname(os.path.abspath(__file__))
HERE = os.path.join(TOOLS, "..", "mendan")
AUD = os.path.join(HERE, "audio")
REPORT = os.path.join(TOOLS, "audio_check_report.md")
MAX_ROUNDS = 2
MODEL = "gemini-3.8-flash"
sys.path.insert(0, TOOLS)
import build_audio as BA

S = json.load(open(os.path.join(HERE, "scenario.json"), encoding="utf-8"))
P = BA.plan(S)
SPEAKER_JA = {"patient": "ソラさん", "doctor": "教員", "coach": "講評"}

def ask(f, script, k):
    q = (
        "添付の日本語音声を、聞こえたとおりに一字一句書き起こしてください。英語や記号が読み上げられていればそのまま書きます。\n"
        "比較用の台本: 「" + script + "」\n"
        "句読点や間の違い、表記だけの違い（漢字とかな、数字の書き方、①②③を「ひとつめ、ふたつめ、みっつめ」と読むこと、「…」などの記号、括弧内）は差に数えません。読まれた音が台本と同じなら一致です。\n"
        "それ以外で、台本と音声で違う語があれば列挙してください。対象: 語の抜け、付け足し（「えっと」「はい」「あ、」なども含む）、言い換え、数字や英字の読み違い、英語の感情タグの読み上げ。\n"
        "完全に一致なら differences は空の配列にします。\n"
        'JSONのみで答えてください: {"transcript": "...", "differences": ["..."]}'
    )
    b = {
        "contents": [{"parts": [{"text": q}, {"inlineData": {"mimeType": "audio/mp3", "data": base64.b64encode(open(os.path.join(AUD, f), "rb").read()).decode()}}]}],
        "generationConfig": {"responseMimeType": "application/json"},
    }
    for i in range(4):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(
                f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
                data=json.dumps(b).encode(), headers={"Content-Type": "application/json", "x-goog-api-key": k},
            ), timeout=240))
            return json.loads(r["candidates"][0]["content"]["parts"][0]["text"])
        except Exception as e:
            print("retry", f, e, file=sys.stderr); time.sleep(6 * (i + 1))
    return {"transcript": "", "differences": ["（聞き取りに失敗）"]}

NOISE = re.compile(r"句読点|間が|ポーズ|イントネーション|完全に一致|違いはありません|差はありません|^なし$|表記の違い|ひとつめ|ふたつめ|みっつめ")

def main(argv):
    k = BA.key()
    if not k:
        print("API キーが見つかりません。")
        return 2
    man = BA.load_manifest()
    targets = [a if a.endswith(".mp3") else a + ".mp3" for a in argv] or sorted(f for f in P if f in man)
    no_audio = sorted(f for f in P if f not in man)

    def check(f):
        j = ask(f, P[f]["script"], k)
        diffs = [x for x in (j.get("differences") or []) if isinstance(x, str) and x.strip() and not NOISE.search(x)]
        return f, (j.get("transcript") or "").strip(), diffs

    result = {}
    todo = list(targets)
    for rnd in range(MAX_ROUNDS + 1):
        with cf.ThreadPoolExecutor(4) as ex:
            res = list(ex.map(check, todo))
        bad = []
        for f, t, d in res:
            r = result.setdefault(f, {"rounds": 0, "rebuilt": 0})
            r.update(transcript=t, diffs=d); r["rounds"] += 1
            if d:
                bad.append(f); print(f"[round {rnd}] NG {f} | {t} | {d}")
        print(f"[round {rnd}] {len(res) - len(bad)}/{len(res)} OK", flush=True)
        if not bad or rnd == MAX_ROUNDS:
            break
        subprocess.run([sys.executable, os.path.join(TOOLS, "build_audio.py"), "--force", *bad], check=True)
        for f in bad:
            result[f]["rebuilt"] += 1
        todo = bad

    write_report(result, no_audio)
    ng = [f for f, r in result.items() if r["diffs"]]
    print("NG:", ng if ng else "none", "| 音声のない台詞:", len(no_audio))
    return 1 if ng or no_audio else 0

def write_report(result, no_audio):
    rows = []
    esc = lambda s: s.replace("|", "｜").replace("\n", " ")
    for f in sorted(P):
        if f not in result:
            continue
        p, r = P[f], result[f]
        verdict = "一致" if not r["diffs"] else "不一致: " + "；".join(r["diffs"])
        if r["rebuilt"]:
            verdict += f"（{r['rebuilt']}回作り直し）"
        rows.append(f"| {f} | {SPEAKER_JA[p['speaker']]} | {esc(p['script'])} | {esc(r['transcript'])} | {verdict} |")
    n_ok = sum(1 for r in result.values() if not r["diffs"])
    head = (
        f"# 音声の聞き取り照合\n\n"
        f"- 実施: {time.strftime('%Y-%m-%d %H:%M')}\n"
        f"- 聞き取り: {MODEL}。合成: {BA.MODEL}（ソラさん {BA.VOICE['patient']}、教員 {BA.VOICE['doctor']}、講評 {BA.VOICE['coach']}）\n"
        f"- 台本の音声 {len(P)} 本のうち、照合 {len(result)} 本、一致 {n_ok} 本、音声なし {len(no_audio)} 本\n\n"
        "| ファイル名 | 話者 | 台本の文 | 聞き取った文 | 判定 |\n|---|---|---|---|---|\n"
    )
    open(REPORT, "w", encoding="utf-8").write(head + "\n".join(rows) + "\n")
    print("report:", REPORT)

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
