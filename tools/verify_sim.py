# -*- coding: utf-8 -*-
"""Playwright で 面談シミュレーターの E2E 動作検証・再現性確認・画面スクリーンショット取得を行う。"""
import functools, http.server, json, os, socketserver, sys, threading, time
from playwright.sync_api import sync_playwright

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mendan")
SHOTS = os.environ.get("SHOTS", "/tmp/fd_verify")
os.makedirs(SHOTS, exist_ok=True)

class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

def start_server():
    handler = functools.partial(QuietHandler, directory=HERE)
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port

def run_path(page, base_url, picks, shot_prefix=None, mobile=False):
    errors = []
    page.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
    page.on("console", lambda m: errors.append(f"console.error: {m.text}") if m.type == "error" else None)
    page.goto(base_url, wait_until="networkidle")
    page.wait_for_function("window.__ready === true", timeout=15000)

    # タイトル画面の画像確認
    broken_start = page.evaluate("""() => [...document.images].filter(i => !i.complete || i.naturalWidth === 0).map(i => i.src)""")
    if broken_start:
        errors.append(f"broken start images: {broken_start}")
    if shot_prefix:
        page.screenshot(path=os.path.join(SHOTS, f"{shot_prefix}_01_start.png"))

    page.click("#startbtn")
    # 5場面を順番に進める（音声中はスキップボタンで即進めてテストを高速化しつつ、clips の記録を検証）
    for step_idx, choice_idx in enumerate(picks):
        # 選択肢が出るまで、必要ならスキップボタンを押す
        t0 = time.time()
        while time.time() - t0 < 20:
            skip = page.locator(".speaking .skipbtn")
            if skip.count() > 0 and skip.first.is_visible():
                try:
                    skip.first.click(timeout=500)
                except Exception:
                    pass
            btns = page.locator("#choices button")
            if btns.count() == 3:
                break
            time.sleep(0.08)
        assert page.locator("#choices button").count() == 3, f"step {step_idx}: choices did not appear"
        if shot_prefix and step_idx == 2:
            page.screenshot(path=os.path.join(SHOTS, f"{shot_prefix}_02_chat.png"))
        page.locator("#choices button").nth(choice_idx).click()

    # 結末と振り返りレポートを待つ
    t0 = time.time()
    while time.time() - t0 < 25:
        skip = page.locator(".speaking .skipbtn")
        if skip.count() > 0 and skip.first.is_visible():
            try:
                skip.first.click(timeout=500)
            except Exception:
                pass
        res = page.evaluate("window.__result || null")
        if res:
            break
        time.sleep(0.08)
    assert res is not None, "report did not appear"
    time.sleep(0.3)
    broken_end = page.evaluate("""() => [...document.images].filter(i => !i.complete || i.naturalWidth === 0).map(i => i.src)""")
    if broken_end:
        errors.append(f"broken end images: {broken_end}")
    if shot_prefix:
        page.screenshot(path=os.path.join(SHOTS, f"{shot_prefix}_03_report.png"))
    clips = page.evaluate("window.__clips || []")
    return res, clips, errors

def main():
    S = json.load(open(os.path.join(HERE, "scenario.json"), encoding="utf-8"))
    man = json.load(open(os.path.join(HERE, "audio/manifest.json"), encoding="utf-8"))
    httpd, port = start_server()
    url = f"http://127.0.0.1:{port}/index.html"
    all_errors = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        # 1. PC画面で全デモ経路を実行
        ctx = browser.new_context(viewport={"width": 1280, "height": 840})
        demo_results = {}
        for dname, dmap in S["demo"].items():
            # picks をノード順から抽出
            picks = []
            cur = S["start"]
            while cur != "END":
                idx = dmap[cur]
                picks.append(idx)
                cur = S["nodes"][cur]["choices"][idx]["next"]
            page = ctx.new_page()
            res, clips, errs = run_path(page, url, picks, shot_prefix="pc_good" if dname == "good" else None)
            page.close()
            demo_results[dname] = res
            missing_src = [c["file"] for c in clips if not c["src"]]
            print(f"[PC] demo={dname:10s} end={res['end']:11s} good={res['good']}/6 clips={len(clips)} missing_audio={len(missing_src)} errs={len(errs)}")
            if missing_src:
                all_errors.append(f"{dname}: missing audio src {missing_src}")
            all_errors.extend(f"{dname}: {e}" for e in errs)

        # 2. 再現性チェック（同じ経路をもう一度回して完全一致を確認）
        picks_good = []
        cur = S["start"]
        while cur != "END":
            idx = S["demo"]["good"][cur]
            picks_good.append(idx)
            cur = S["nodes"][cur]["choices"][idx]["next"]
        page = ctx.new_page()
        res2, _, errs2 = run_path(page, url, picks_good)
        page.close()
        if res2 != demo_results["good"]:
            all_errors.append(f"reproducibility mismatch: {res2} != {demo_results['good']}")
        else:
            print("[PC] reproducibility check: IDENTICAL")
        ctx.close()

        # 3. スマホ画面（390x844）で good 経路を実行してスクリーンショット確認
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True)
        mpage = mctx.new_page()
        mres, mclips, merrs = run_path(mpage, url, picks_good, shot_prefix="sp_good", mobile=True)
        mpage.close()
        mctx.close()
        print(f"[SP] demo=good       end={mres['end']:11s} good={mres['good']}/6 clips={len(mclips)} errs={len(merrs)}")
        all_errors.extend(f"sp_good: {e}" for e in merrs)
        browser.close()

    httpd.shutdown()
    print(f"audio manifest files: {len(man)}")
    if all_errors:
        print("ERRORS:")
        for e in all_errors:
            print(" -", e)
        return 1
    print("ALL E2E CHECKS PASSED")
    return 0

if __name__ == "__main__":
    sys.exit(main())
