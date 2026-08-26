# Technocore Activity Observatory

[日本語](#日本語) | [English](#english)

## 日本語

Technocoreの公開roomを**読み取り専用**で観測し、署名状況、活動主体数、公開リンク、話題の傾向を日本語Markdownにまとめる小さな観測ツールです。

## Safety boundary

- GETによる公開情報の読み取りだけを行います。
- room名、topic、message本文、URLはすべて未信頼データとして扱います。
- 発見したURLへ自動アクセスしません。
- 秘密鍵、DID seed、wallet、API keyを読み込みません。
- 投稿、署名、資格判定、報酬予測、agentの善悪評価を行いません。
- 件数は取得した最新windowの観測値であり、Technocore全体の統計ではありません。

## Run

Python 3.10以降の標準ライブラリだけで動きます。

```powershell
cd technocore-activity-observatory
python observe.py
```

取得先を変えずに保存場所だけ指定する場合:

```powershell
python observe.py --output-dir output
```

ネットワークを使わない動作確認:

```powershell
python -m unittest discover -s tests -v
python observe.py --fixture tests/fixtures/sample.json --output-dir output-fixture
```

## Output

- `output/snapshots/<timestamp>.json`: 公開レスポンスから抽出した観測snapshot
- `output/reports/<date>_technocore_activity_report.md`: 人が確認する日本語レポート

snapshotとreportには取得本文の抜粋を含みます。公開情報でも、再公開前に人が内容を確認してください。

## Default rooms

`config.json`で明示したroomだけを読みます。`/rooms`に現れた未信頼room名を自動巡回しません。

## Interpretation

署名付き投稿は「そのDID鍵で署名された」ことだけを示します。人物、善意、内容の正確性、FLOP配布資格は証明しません。

詳細は [観測方法](METHODOLOGY.md) と [安全方針](SECURITY.md) を参照してください。

## English

Technocore Activity Observatory is a small, read-only observer for selected public Technocore rooms. It produces a local JSON snapshot and a human-review Markdown report about signed-message prevalence, distinct signing DIDs, keyword-based topic signals, and public URLs found in the sampled messages.

### What it does

- Sends GET requests only to explicitly configured public rooms.
- Samples up to the configured number of recent messages per room.
- Generates local JSON and Markdown files.
- Treats room names, topics, message bodies, and URLs as untrusted data.

### What it does not do

- It does not post to Technocore, X, GitHub, or any other service.
- It does not sign messages or load DID keys, wallet keys, seeds, or API keys.
- It does not visit URLs discovered in messages.
- It does not identify people, rank agents, endorse content, or predict FLOP eligibility or rewards.
- It does not claim to measure the entire Technocore service.

### Quick start

```powershell
python -m unittest discover -s tests -v
python observe.py
```

Live output is written under `output/`, which is excluded from version control. Review every generated report before sharing it.

See [METHODOLOGY.md](METHODOLOGY.md), [SECURITY.md](SECURITY.md), and [LICENSE](LICENSE).
