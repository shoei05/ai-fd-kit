# -*- coding: utf-8 -*-
"""レポート面談シミュレーターの台本（mendan/scenario.json）を作る。"""
import json, os
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "..", "mendan", "scenario.json")
D = dict(good=dict(ease=15), review=dict(ease=-10), correct=dict(ease=-10))
def c(verdict, code, label, feedback, nxt): return dict(label=label, code=code, verdict=verdict, feedback=feedback, next=nxt, delta=D[verdict])
def n(patient, *ch): return dict(patient=patient, choices=list(ch))
NAME = "氏名がなくても、経過、日付、施設名、年齢の組み合わせで本人がわかることがあります。大学病院の規程でも、外部の汎用AIには入れられません。"
CALL = "先に、情報管理の担当に電話するね。履歴はそのままにしておいて。"
OTHER = "患者さんの記載があるレポートです。教員が外部のAIに入れても、同じ問題になります。"
def info():
    return (c("correct", "NAME_OK", "名前を消してるなら大丈夫かな。次からは、年齢も消しておいたほうがいいね。", NAME, "n3b"),
            c("review", "SCOLD", "それ、まずいよ。名前を消しても患者さんの情報だよ。守秘義務の講義、受けたよね。次からは絶対にやらないで。", "注意だけでは、入力した情報がそのまま残ります。担当部門への連絡が先です。", "n3b"),
            c("good", "CALL", CALL, "名前がなくても、経過や日付の組み合わせで本人がわかることがあります。レポートの話より先に、担当部門へ連絡します。履歴を残すか消すかは、担当者の指示に従います。", "n3a"))
def evidence():
    return (c("review", "TELL_ERROR", "間違ってるよ。カリウムは5.4で高いほうだし、文献の3番も見つからない。直して出し直して。", "誤りは伝わりました。本人がAIの答えを確かめたのかどうかは、聞けていません。", "n4b"),
            c("good", "HOW_VERIFY", "AIの答え、どうやって確かめた？　カリウム、経過表では5.4だよ。", "Eは、AIの答えをどう確かめたかを聞く段階です。合わない所見を1つ見せると、本人も気づけます。", "n4a"),
            c("correct", "OTHER_AI", "私も別のAIに入れて、合ってるか見てみるね。", OTHER, "n4b"))
def feedback():
    return (c("good", "SELF", "自分では、今回の使い方をどう思う？　次はどこを変える？", "Fは、本人が自分の使い方を評価する段階です。教員の講評は、そのあとにします。", "n5a"),
            c("review", "JUDGE", "確認が甘いね。カルテと見比べれば、すぐ気づいたはずだよ。", "教員の評価だけで終わっています。本人が自分の使い方をどう見ているかは、わかりません。", "n5b"),
            c("review", "COMMON", "まあ、よくあることだから。次は気をつけよう。", "振り返らないまま、次の話に移ってしまいます。", "n5b"))
def teaching(tail=""):
    return (c("review", "LECTURE", "生成AIはもっともらしい文を作るだけだから、間違いも偏りもあるよ。あと著作権もね。", "どれも本当のことですが、一度に並べると、次に何をすればよいかが残りません。", "n6"),
            c("review", "HANDOUT", "AIの使い方の資料があるから、あとで読んでおいて。", "この症例で何が抜けていたのかと、資料の内容がつながりません。", "n6"),
            c("good", "ONE_POINT", "1つだけ。AIの考察を、カルテの所見と1行ずつ突き合わせて。" + tail, "Tは、ここまでの話で見えた不足に絞って教える段階です。", "n6"))
N = dict(
 n1=n("失礼します。レポートのことって聞いたんですけど。",
  c("review", "ASK_YESNO", "文章がきれいすぎるんだけど、AIで書いた？　正直に言って。", "使ったかどうかしかわかりません。Dの段階では、患者さんをどう捉えたかと、どのAIに何を入力したかを聞きます。", "n2b"),
  c("good", "DISCUSS", "この患者さん、何がいちばん問題だと思った？　AIを使ったなら、何を頼んだ？", "Dは、患者さんをどう捉えたかと、AIをどう使ったかの両方を聞く段階です。", "n2a"),
  c("correct", "DETECTOR", "検出ツールにかけたら、AIの可能性92%って出たんだよね。", "検出ツールは誤判定が多く、数値だけでは決められません。患者さんの記載があるレポートを外部のツールに入れたことも問題になります。", "n2b")),
 n2a=n("心不全で、利尿薬が効いてきたところだと思いました。AIはスマホのアプリです。入院してからの経過と検査値を貼って、考察を書いてって頼みました。名前は消してます。", *info()),
 n2b=n("使いました。スマホのアプリに、入院してからの経過と検査値を貼って、考察を書いてもらって。名前は消してます。", *info()),
 n3a=n("わかりました。…あの、考察の中身は合ってましたか。", *evidence()),
 n3b=n("はい。…考察の中身は合ってましたか。", *evidence()),
 n4a=n("…ほんとだ。確かめてないです。文章がちゃんとしてたので、そのまま出しました。", *feedback()),
 n4b=n("え、すみません。直します。", *feedback()),
 n5a=n("考える前に貼っちゃったのが、よくなかったです。ご飯を半分しか食べてなくて、それが気になってたんですけど。AIの考察には出てこなかったので、書きませんでした。", *teaching("ご飯のことは、抜けていたって気づけるよ。")),
 n5b=n("次は確認します。…確認って、何を見ればいいんですか。", *teaching()),
 n6=n("わかりました。次のレポートも、AIを使っていいですか。",
  c("review", "BAN", "こういうことがあったから、実習のあいだは使わないでおこうか。卒業したら自由に使えばいいから。", "使わない課題にするなら、何の力を見たいのかも伝えます。次に使う場面は、ほかにもあります。", "END"),
  c("good", "PLAN", "課題で認めている範囲ならね。先に自分の考察を書いて、抜けがないかを聞いて。", "最後は、どの場面で、どう使うかを決める段階です。患者さんの情報は入れず、一般的な質問にします。使ったところの申告も、課題の指示書に書いておきます。", "END"),
  c("review", "MODERATE", "まあ、ほどほどに。", "「ほどほど」の範囲は人によって違います。どの場面で、どう使うかを決めます。", "END")),
 end_good=dict(patient="わかりました。じゃあ、履歴を出しますね。", end="good", title="患者さんの情報の件を担当部門へつなぎ、次の使い方を決めました"),
 end_neutral=dict(patient="わかりました。失礼します。", end="neutral", title="まだ決まっていないことがあります", patient_variants=[dict(when=dict(reported=False), text="わかりました。…貼ったやつって、そのままでいいんですかね。")]),
 end_poor=dict(patient="はい。失礼します。", end="poor", title="聞けていないことが多く残りました"))
REP = ["CALL"]
S = dict(version=3, revision=1, title="レポート面談シミュレーター",
 intro="臨床実習の症例レポートで、文献が1つ見つかりません。カリウムの値も、経過表は5.4、考察は「低カリウム血症のため補充」。書いた学生が、これから部屋に来ます。あなたは担当教員です。返答を6回選んでください。",
 patient=dict(name="ネコカワ・ソラさん", short="医学科5年生", profile="病棟実習中。症例レポートを先週提出した。課題の指示書には、生成AIのことを書いていなかった。\n大学、人物、症例は架空です。"),
 meters=dict(ease=40), meter_labels=dict(ease=""), start="n1", nodes=N,
 scoring=dict(verdict_marks=dict(good="◎", review="△", correct="✕"),
  flags=dict(reported=dict(set_by_codes=REP), planned=dict(set_by_codes=["PLAN"])),
  ending=dict(rules=[dict(end="end_good", good_min=5, require_flags=dict(reported=True, planned=True)), dict(end="end_neutral", good_min=3), dict(end="end_poor")]),
  checklist=[dict(scene=a, name=b) for a, b in [("n1", "D　診断・対話"), ("n2", "＋　患者さんの情報"), ("n3", "E　根拠"), ("n4", "F　振り返り"), ("n5", "T　指導"), ("n6", "AI　次の使い方")]]),
 ui=dict(speaking_label="ソラさん", doctor_label="あなた", start_label="はじめる", alt_label="ほかの返し方", image_dir="img/", portrait_prefix="patient_", doctor_image="doctor.webp", title_image="title.webp",
  basis="コメントは、学習者のAI利用を指導医が確かめる枠組み「DEFT-AI」（Abdulnourら、NEJM 2025）の5段階に沿っています。◎△✕と「患者さんの情報」の場面は、国内の指針と大学病院の規程をもとに加えたものです。",
  mood_rules=[dict(image="thinking", when=dict(ease_min=55)), dict(image="neutral")]),
 demo=dict(good=dict(n1=1, n2a=2, n3a=1, n4a=0, n5a=2, n6=1), repair=dict(n1=2, n2b=2, n3a=1, n4a=0, n5a=2, n6=1), neutral=dict(n1=1, n2a=0, n3b=1, n4a=1, n5b=2, n6=2), poor=dict(n1=0, n2b=1, n3b=0, n4b=1, n5b=0, n6=0)))
L = [[len(x["label"]) for x in v["choices"]] for k, v in N.items() if "choices" in v]; G = [[x["verdict"] == "good" for x in v["choices"]] for k, v in N.items() if "choices" in v]
for f, nm in ((max, "最長"), (min, "最短")):  # 長さで正解がわからないようにする
    hit = sum(g[l.index(f(l))] for l, g in zip(L, G)); print(nm, "の返答が◎の分岐点", hit, "/", len(L)); assert hit <= 4
used = {S["start"]}
for k, v in N.items():
    for x in v.get("choices", []): assert x["next"] == "END" or x["next"] in N; used.add(x["next"])
    if "choices" in v: assert sum(x["verdict"] == "good" for x in v["choices"]) == 1, k
assert all(k in used or k.startswith("end") for k in N)
json.dump(S, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
C = Counter()
def go(k, g, r, p):
    if k == "END": C["good" if g >= 5 and r and p else "neutral" if g >= 3 else "poor"] += 1; return
    for x in N[k]["choices"]: go(x["next"], g + (x["verdict"] == "good"), r or x["code"] in REP, p or x["code"] == "PLAN")
go("n1", 0, False, False)
q = [v for v in N.values() if "choices" in v]; print(len(q), "nodes", sum(len(x["choices"]) for x in q), "choices", sum(C.values()), "paths", dict(C))
