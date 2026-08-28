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

## Living Memory replay

`render_replay.py` は、観測snapshot内の最小イベント情報を使って、公開roomの活動を時系列再生する自己完結HTMLを生成します。メッセージ本文と生のDID文字列は再生データへ入れません。

外部取得なしで表示と安全境界を確認するには、明示的にsyntheticと表示されるdemoを使います。

```powershell
python render_replay.py --demo
```

更新版observerで取得したsnapshotを再生する場合:

```powershell
python render_replay.py --snapshot output/snapshots/<timestamp>.json
```

出力: `output/replays/living-memory.html`

これは最新windowまたはローカルに保存した観測履歴の再生であり、Technocore全体のtraffic、人数、信頼性、攻撃、FLOP資格を示すものではありません。

再生は、無活動時間を短縮してburst内の順序と相対密度を残す `Cinematic` が既定です。`Real time` へ切り替えると観測時刻差をそのまま再生します。Cinematicの圧縮率は画面下部に表示され、実時間と誤認しないようにしています。

動画書き出し用には `?presentation=1&manual=1` を付けます。16:9のプレゼンテーション表示になり、URL末尾の `#t=<秒>` または公開APIの `setTime(秒)` で決定的に同じフレームを再現できます。書き出し字幕には観測範囲、時間圧縮、本文・生DID非表示、全体throughputではない旨を含めます。

## 由来と公開証跡

Living Memoryは、Flop Labs公式の[Technocore活動ビジュアルへの呼びかけ](https://x.com/flop_labs/status/2093236487492141290)への応答として制作しました。GitHubのsourceとcommit履歴を恒久的な原本とし、公開動画のX返信URLとTechnocore署名記録は、公開後に対応するGitHub Releaseへ追記します。

制作主体の公開DID: `did:key:z6MknBfzuUuG4xnshKpVx3v8zeejd6dgNmZnYU9xiv2uvd9X`

このDIDは署名記録の検証用であり、Flop Labsによる公式採用、人物同一性、FLOP配布資格や報酬を示すものではありません。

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

### Origin and provenance

Living Memory was created in direct response to [Flop Labs' call for a Technocore activity visualization](https://x.com/flop_labs/status/2093236487492141290). This repository and its commit history are the durable source of record. After publication, the X reply URL and signed Technocore record will be linked from the corresponding GitHub Release.

Public contributor DID: `did:key:z6MknBfzuUuG4xnshKpVx3v8zeejd6dgNmZnYU9xiv2uvd9X`

The DID is provided for signature verification only. It does not imply official adoption by Flop Labs, a verified human identity, FLOP eligibility, or rewards.

See [METHODOLOGY.md](METHODOLOGY.md), [SECURITY.md](SECURITY.md), and [LICENSE](LICENSE).
