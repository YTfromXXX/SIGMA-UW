# 環境の整え方

## 1. 手順
前提: Python 3.12、git。(Node 22 は、`COMMUNICATE` のフロントエンドを動かすときだけ必要です。)

```bash
git clone https://github.com/YTfromXXX/sigma-uw && cd sigma-uw
bash scripts/bootstrap.sh                  # 自前の道具とテスト(27件)
bash scripts/bootstrap.sh --communicate    # さらに COMMUNICATE を固定コミットで取り込み、そのテストも実行
```
- Codespaces / Dev Container では、作成時に `bootstrap.sh`(`--communicate` なし)が自動で走ります。
- **鍵は、読みません。書きません。**(APIの鍵は、環境変数か Codespaces Secrets だけに置き、ファイルやチャットには置かない)

## 2. ご依頼の項目が、どこにあるか
| 項目 | 場所 | 状態 |
|---|---|---|
| OS(PinkPop OS) | `COMMUNICATE: ppc_sdk/` | SDKとして実装あり。**画面(FAIRY_OS の GUI)は未実装**(`docs/plans/2026-12-25_unity_luna_and_fairy_gui.md` に設計のみ) |
| Pop Pass ログイン | `COMMUNICATE: ppc_sdk/passlogin.py` | **実装済み**(署名つきチケット、1枚1回、そっくりドメインや外部URLを拒否) |
| ブラウザー(Pinkpop派生) | `COMMUNICATE: docs/plans/2026-12_sonnet_browser_carnav.md` | 計画のみ。上のログインが入口 |
| 19のチャンネル | `COMMUNICATE: datasets/teaching_corpus/channels.json` | あり(20番目の枠は luna-6) |
| 3Dモデル(ルナ) | `COMMUNICATE: datasets/teaching_corpus/luna_rig_spec.json` | **仕様のみ**(19ボーン、3スキン)。モデル本体は無い |
| ゲームキャラクター6人 | `data/roster.json` | **このリポジトリで作成**(仮。6人目は未定) |
| カセット(FairyLifeGame / FairySpiral) | `data/catalog.json` | **このリポジトリで作成**(下書きのみ。販売はしない) |
| アプリ UpDoll | — | **クレジットの規則待ち**。受け取ったPDFに、規則は無し(`docs/UPDOLL_RULES_INTAKE.md` の第4章)。`COMMUNICATE` が参照する `UpDoll/README.md` も、どこにもありません |
| ウィッグ・衣装・靴(フェアリー「ピッパ」) | `data/persona_fairy_gemyellow.json` | **このリポジトリで作成**(仮。`docs/PERSONA_FAIRY_GEMYELLOW.md`) |
| GIF背景セット | `assets/backgrounds/`、`data/gif_backgrounds.json` | **このリポジトリで作成**(4種、独自の絵。コードで再生成できる) |
| 5秒・20秒のGIF | `sigma_uw/gifgen.py` | **このリポジトリで作成**(テスト済み) |
| 招待コード・同意・削除(cure-api) | 別にお渡ししたキット(ZIP) | このリポジトリには、**まだ統合していません** |
| 映像編集のための人員配置 | — | **定義が無いため未着手**(`docs/SCOPE_AND_LIMITS.md` の質問) |

## 3. GIFを作る(5秒と20秒、版を全部残す)
```bash
python -m sigma_uw.gifgen --image subject.png --title "Luna-6 swim" --motion float --silhouette luna --out out
```
- 動きは `float / pulse / sway / orbit / glow`。どれも5秒周期なので、5秒版は1周、20秒版は4周して、**つなぎ目なくループ**します。
- `--background bg.png` で背景の絵を指定できます(「GIF背景セット」)。指定しなければ、無地です。
- 出力: `out/<題名>/v001/{5s.gif, 20s.gif, meta.json}`。**上書きせず、`v002`、`v003`…と版を残します**。`out/index.json` に、タグ `title:… silhouette:… motion:…` つきで一覧が入ります。
- 元の絵は、**ハッシュだけ**を記録します(絵本体も、ファイルの場所も残しません)。
- **権利を持つ絵だけを使ってください。**道具は、権利を確認しません。見本 `docs/img/demo_float_5s.gif` は、自作の図形です。
- 同じ入力から、同じファイルができます(再現できます)。
- Pillowは、連続した同じコマを1つにまとめて保存するため、`frames_stored` が `frames_rendered` より少なくなることがあります。**全体の時間(5000 ms / 20000 ms)は正確**です。

## 4. 変更を入れるとき
- `python -m sigma_uw.data_check` と `python -m pytest -q` を通してから。
- `data/catalog.json` の `listing_status` などを書き換えると、検査が失敗します。**意図した仕様です**(`docs/SCOPE_AND_LIMITS.md`)。
