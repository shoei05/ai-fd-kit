# 教員のための生成AI練習キット

医学・医療系の教員が、講義やFDですぐ試せる教材です。登録は不要で、入力した内容はどこにも送信しません。

https://shoei05.github.io/ai-fd-kit/

| 教材 | 内容 |
|---|---|
| [レポート面談シミュレーター](https://shoei05.github.io/ai-fd-kit/mendan/) | 生成AIで書いたらしい症例レポートについて、医学科5年生のネコカワ・ソラさんと話します。返答を5回選ぶ分岐型ロールプレイで、最後に場面ごとの振り返りが出ます。約4分です。 |
| [指示文メーカー](https://shoei05.github.io/ai-fd-kit/maker/) | 課題の指示書とAI利用申告書、小テストを作る指示文、会議メモを整理する指示文を、項目を選んで作ります。 |

登場する大学、人物、症例はすべて架空です。

## 面談シミュレーターの構成

- 5場面、13の分岐点、選択肢39、経路は243通りです。同じ返答を選べば、いつも同じ結果になります。
- 返答ごとに ◎（事実と本人の説明を確かめる返答）、△（聞き方や順序を見直したい返答）、✕（情報の扱いや手続きのうえで訂正が必要な対応）と解説が出ます。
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

## 作成とライセンス

作成は香田将英（東北大学大学院医学系研究科 公衆衛生学分野）です。音声は Google Gemini 3.8 Flash TTS、絵は Gemini 2.5 Flash Image で生成しました。コードと台本は MIT ライセンスです。
