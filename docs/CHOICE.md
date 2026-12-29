# どのリポジトリを土台にするか(2026-12-29 時点)

2つの候補を、実際に取得して比べました。

| 観点 | `SUPERGENESIS-xlv/COMMUNICATE` | `SUPERGENESIS-xlv/Sig2` |
|---|---|---|
| ファイル数 | 331 | **2**(README と LICENSE だけ) |
| 実装 | `ppc_sdk/`(PinkPop OS、Pop Passログイン)、`cure_oracle/qpu_lego/`、`datasets/teaching_corpus/`(19チャンネル、ペルソナ、ルナの3Dモデル仕様、Luna-6の通信なしエンジン) | なし |
| テスト・CI | あり。下記のとおり、固定したコミットで156件が通り、1件が元から失敗 | なし |
| 計画書 | `docs/plans/` に30件ほど | なし |
| ライセンス | **ファイルなし**(下の注意) | Apache-2.0 |

## 決定
**実装の土台は `COMMUNICATE`**。実体があるのは、こちらだけです。

- `Sig2` は、いまは空の入れ物です。**`sig2.online` の玄関(公開用のページ)の置き場**として、将来使う案にとどめます。
- `SIGMA-UW`(このリポジトリ)は、**環境と構築の入口**を受け持ちます。`COMMUNICATE` を、**固定したコミット**で取り込みます(`scripts/bootstrap.sh --communicate`)。コードをここへ複製はしません。

## 取り込みのルール
- 固定するコミット: `3dd0a5307b72c35165c05122a0aa5d5163437bd9`(`COMMUNICATE` の `Add files from Codespaces`)。
- 上げるときは、何が変わったかを読んで、`scripts/bootstrap.sh` の `COMMUNICATE_SHA` を**意図して**書き換えます。
- 取り込み先 `vendor/` は、Gitの管理外です(`.gitignore`)。

## 注意すること
1. **`COMMUNICATE` に、ライセンスのファイルがありません。** 公開リポジトリでも、ライセンスが無いと、既定では、他の人が再利用・再配布できません。共同作業や配布をするなら、ライセンスを決めてください(`Sig2` と `SIGMA-UW` は Apache-2.0 です)。
2. **固定したコミットで、テスト1件が元から失敗します**: `tests/backend/test_am_files.py::test_transfer_archive_carries_the_fold_files`。原因は、`FOLD/src/am.txt` がGitで管理されているのに、転送用アーカイブの道具が、これを入れてしまうことです(テストは、入れない前提です)。私は `COMMUNICATE` を書き換えていません。`scripts/bootstrap.sh` は、この1件だけを名前で除外し、他の失敗は検出します。
3. `COMMUNICATE` の `.github/copilot-instructions.md` には、このプロジェクトの決まり(鍵を置かない、仮の数値は DEMO と表示、第三者のロゴを使わない、提携を主張しない)があります。SIGMA-UW も、同じ方針に従います。
