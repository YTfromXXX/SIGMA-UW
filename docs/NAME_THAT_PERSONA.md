# Name That Persona (作業名・草稿)

**状態: 仕組みだけ。実データは、まだありません。**

## 課題と採点
- 課題: ラベルのない文章を、どの席(S1〜S10=ハーブ、N1〜N8=花。合計18)が書いたかを当てる。
- 採点: **バランス精度**(席ごとの再現率の平均)。**偶然の水準は 1/18**(約5.6%)。
- 分割: 文章のid のハッシュで固定(順番や乱数に依存しない)。約2割がテスト。
- 配布: ファイルごとの SHA-256 と、全体の **Merkleルート**(`MANIFEST.json`)。改ざんは `verify_release` で検出。
- 配布物の形は Kaggle 風(`train.csv`、`test.csv`、`sample_submission.csv`、`solution.csv`(非公開))ですが、**Kaggle のコンペとは別物で、そのデータは一切使いません**。

## 使い方
```bash
python -m sigma_uw.name_that_persona demo OUT_DIR   # 合成データで、仕組みの動作確認
python -m pytest tests/test_name_that_persona.py
```

## 実データの取り込み
1. `docs/templates/passages_template.csv` をコピーし、見本の2行を消して、文章を入れる(列: `id, seat, text, source, licence`)。`.jsonl` でも可。
2. `python -m sigma_uw.name_that_persona build PASSAGES.csv OUT_DIR`
3. 次のどれかがあると、**何も作らず**に、問題の一覧を出して止まります: 出典か許諾が空、30文字未満、席の名前がS1〜S10、N1〜N8でない、idの重複、**同じ文章が複数の席にある**、1席あたり20本未満。
4. 通ると、`synthetic_demo: false` の配布物と、Merkleルートができます。

## 同梱のデータ
- `data/name_that_persona/passages_claude_written.csv`: **Claude が自分の言葉で書いた、18席×20本=360本**(元の文は `claude_written_passages.txt`)。席ごとの話題と語り口を書き分けてあります。基準の解き方で、バランス精度は約0.39(偶然は約0.056)です。**AI 自身の声の書き分けを測るもので、本物の人の文章ではありません**(配布物の `MANIFEST.json` にも `ai_drafted: true` と注意書きが入ります)。
- `data/name_that_persona/passages_ai_drafted.csv`: 語尾などの「文体カード」から機械的に作った450本。簡単すぎて(基準が1.0)、仕組みの確認にだけ使えます。

## 注意(正直に)
- リポジトリには、各席が書いた**ほんものの文章が、まだありません**(席の名前と所属だけ)。
- `demo` が使うのは、その場で作った**合成データ**です。出る数字(基準の解き方で約0.64など)は、**仕組みの確認用で、どのモデルや人の成績でもありません**。`MANIFEST.json` にも `synthetic_demo: true` と書きます。
- 基準の解き方は、文字1〜3グラムの重心と、コサイン類似度だけです(標準ライブラリのみ)。
- 実データを入れるときは、出典と許諾を台帳に記録し、各席の文章が人の文章の引用でないことを確かめます。
