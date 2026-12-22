# 教員のための生成AI練習キット

医学・医療系の教員が、講義やFDですぐ試せる教材です。登録は不要で、入力した内容はどこにも送信しません。

https://shoei05.github.io/ai-fd-kit/

| 教材 | 内容 |
|---|---|
| [レポート面談シミュレーター](https://shoei05.github.io/ai-fd-kit/mendan/) | 症例レポートをAIに書かせた医学科5年生、ネコカワ・ソラさんと面談します。返答を6回選ぶ分岐型のロールプレイで、約4分です。コメントは、指導の枠組みDEFT-AIの5段階に沿っています。 |
| [指示文メーカー](https://shoei05.github.io/ai-fd-kit/maker/) | 学生に配る課題の指示書とAI利用申告書、教員がAIに渡す指示文（小テスト、コアカリとの対応、会議メモ）のひな形です。選んだ項目を文章に差し込みます。AIの答えにあるコアカリの番号と文を、公式データと照合する欄もあります。ページの中でAIは動いていません。 |
| [食中毒の原因を探す教材](https://shoei05.github.io/ai-fd-kit/outbreak/) | 料理ごとに、食べた人と食べなかった人の発症割合を比べて原因を探します。食事会と数値は架空です。 |
| [有病率を動かす教材](https://shoei05.github.io/ai-fd-kit/ppv/) | 病気のある人の数を動かすと、陽性だった人の内訳と陽性的中率が変わります。数値は架空です。 |

登場する大学、人物、症例はすべて架空です。

## 面談シミュレーターの構成

- 6場面、10の分岐点、選択肢30、経路は729通りです。同じ返答を選べば、いつも同じ結果になります。
- 場面は、D（診断・対話）、E（根拠）、F（振り返り）、T（指導）、AI（次の使い方）の順です。DEFT-AIは、学習者のAI利用を指導医が確かめる枠組みです（Abdulnour RE, Gin B, Boscardin CK. N Engl J Med. 2025;393:786-97. https://doi.org/10.1056/NEJMra2503232 ）。
- DとEの間の「患者さんの情報」は、DEFT-AIにはない場面です。国内の指針と大学病院の規程をもとに加えました。
- ◎、△、✕の区分と台詞は、この教材のために作ったもので、DEFT-AIの論文にはありません。
- 自由な会話で練習したい人のために、お使いの生成AIに貼り付ける指示文（[mendan/prompt.txt](mendan/prompt.txt)）を用意しました。
- `?demo=good`、`?demo=repair`、`?demo=neutral`、`?demo=poor` を付けると、自動で進みます。

## 作り直すとき

台本は `tools/build_scenario.py` にあります。書き換えたあと、次の順に実行します。音声と絵の生成には Gemini の API キー（環境変数 `GEMINI_API_KEY`）を使います。

```bash
python3 tools/build_scenario.py   # 台本 → mendan/scenario.json
python3 tools/build_audio.py      # 変わった台詞の音声だけを合成
python3 tools/check_audio.py      # 音声を聞き取り、台本と照合
python3 tools/verify_sim.py       # 画面を最後まで動かして確認
```

公開後は静的なファイルだけで動くため、利用ごとの費用はかかりません。

## 根拠にした資料

- 香田将英. [医学教育の教材作成と業務に生成AIをどう使うか](https://shoei05.com/articles/3035/)
- 香田将英. [医学・医療系学生のレポートと課題で生成AIをどう扱うか](https://shoei05.com/articles/3036/)
- 香田将英. [臨床実習と臨床研修で生成AIをどう扱うか](https://shoei05.com/articles/3037/)
- TEQSA. [Academic Integrity Toolkit](https://www.teqsa.gov.au/guides-resources/protecting-academic-integrity/academic-integrity-toolkit)
- Perkins M, et al. AI Assessment Scale（2025年改訂版）. https://doi.org/10.53761/rrm4y757
- Masters K, et al. AMEE Guide No. 178. https://doi.org/10.1080/0142159X.2024.2445037
- Liang W, et al. Patterns. 2023. https://doi.org/10.1016/j.patter.2023.100779
- Weber-Wulff D, et al. Int J Educ Integr. 2023. https://doi.org/10.1007/s40979-023-00146-z
- Tseng LP, et al. Nurse Educ Today. 2025. https://doi.org/10.1016/j.nedt.2025.106570
- 文部科学省. 大学・高専における生成AIの教学面の取扱いについて（2023年）
- 厚生労働省. 医療情報システムの安全管理に関するガイドライン 第7.0版（2026年）
- 個人情報保護委員会. 個人情報の保護に関する法律についてのガイドラインに関するQ&A

## コアカリのデータ

指示文メーカーは、[core-curriculum/data](https://github.com/core-curriculum/data) で公開されている医学教育モデル・コア・カリキュラム（令和4年度改訂版）の電子データを、表示のたびに読み込みます。このリポジトリには含めていません。著作権は文部科学省にあり、[文部科学省ウェブサイト利用規約](https://www.mext.go.jp/b_menu/1351168.htm)に従って利用します。

2026年12月22日に、Gemini 3.8 Flash へ3つの授業について4回ずつ、対応する学修目標を5つ挙げるよう尋ねました。URLを渡さないと、60件のうち番号が実在したのは32件、文まで一致したものは0件でした。公式データのURLを渡すと、60件すべてが、番号と文の組で一致しました。

## 作成とライセンス

作成は香田将英（東北大学大学院医学系研究科 公衆衛生学分野）です。音声は Google Gemini 3.8 Flash TTS、絵は Gemini 2.5 Flash Image で生成しました。コードと台本は MIT ライセンスです。
