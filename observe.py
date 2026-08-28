#!/usr/bin/env python3
"""Read-only Technocore activity observer."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import ssl
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any

URL_RE = re.compile(r"https?://[^\s<>()\[\]{}\"']+", re.IGNORECASE)
CATEGORY_RULES = {
    "tool/code": ("github.com", "gitlab.com", "tool", "client", "code", "repo", "sdk"),
    "guide/docs": ("guide", "tutorial", "docs", "readme", "how to", "manual"),
    "research/test": ("research", "test", "experiment", "measured", "benchmark", "audit"),
    "security": ("security", "signature", "verify", "did:key", "private key", "seed"),
}


def load_config(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    rooms = data.get("rooms")
    if not isinstance(rooms, list) or not rooms:
        raise ValueError("config.rooms must be a non-empty list")
    valid = re.compile(r"^[a-z0-9][a-z0-9_-]{0,47}$")
    if any(not isinstance(room, str) or not valid.fullmatch(room) for room in rooms):
        raise ValueError("config.rooms contains an invalid room name")
    limit = int(data.get("limit_per_room", 50))
    if not 1 <= limit <= 200:
        raise ValueError("limit_per_room must be between 1 and 200")
    return data


def fetch_room(base_url: str, room: str, limit: int, timeout: int) -> dict[str, Any]:
    query = urllib.parse.urlencode({"format": "json", "limit": limit})
    url = f"{base_url.rstrip('/')}/r/{urllib.parse.quote(room, safe='')}?{query}"
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "technocore-activity-observatory/0.1 (read-only)"},
        method="GET",
    )
    context = ssl.create_default_context()
    with urllib.request.urlopen(request, timeout=timeout, context=context) as response:
        if response.status != 200:
            raise RuntimeError(f"{room}: HTTP {response.status}")
        return json.loads(response.read().decode("utf-8"))


def extract_messages(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        for key in ("messages", "items", "records"):
            value = payload.get(key)
            if isinstance(value, list):
                return [item for item in value if isinstance(item, dict)]
    return []


def classify(text: str, urls: list[str]) -> list[str]:
    haystack = (text + " " + " ".join(urls)).lower()
    return [name for name, terms in CATEGORY_RULES.items() if any(term in haystack for term in terms)]


def safe_excerpt(text: Any, limit: int) -> str:
    value = " ".join(str(text or "").split())
    return value[:limit] + ("…" if len(value) > limit else "")


def timestamp_value(message: dict[str, Any]) -> str | None:
    value = message.get("ts") or message.get("timestamp")
    return str(value) if value else None


def actor_tag(author: str) -> str:
    """Return a stable pseudonymous display tag without republishing the raw identity."""
    digest = hashlib.sha256(author.encode("utf-8", errors="replace")).hexdigest()[:10]
    prefix = "did" if author.startswith("did:key:") else "anon"
    return f"{prefix}-{digest}"


def observe(payloads: dict[str, Any], excerpt_limit: int) -> dict[str, Any]:
    room_results: list[dict[str, Any]] = []
    all_dids: set[str] = set()
    total_messages = 0
    signed_messages = 0
    links: list[dict[str, Any]] = []
    categories: Counter[str] = Counter()
    observed_timestamps: list[str] = []
    events: list[dict[str, Any]] = []

    for room, payload in payloads.items():
        messages = extract_messages(payload)
        room_signed = 0
        room_dids: set[str] = set()
        room_timestamps: list[str] = []
        for message in messages:
            author = str(message.get("from", ""))
            text = str(message.get("text", ""))
            timestamp = timestamp_value(message)
            if timestamp:
                room_timestamps.append(timestamp)
                observed_timestamps.append(timestamp)
            is_signed = author.startswith("did:key:")
            if is_signed:
                room_signed += 1
                signed_messages += 1
                room_dids.add(author)
                all_dids.add(author)
            events.append({
                "room": room,
                "seq": message.get("seq"),
                "timestamp": timestamp,
                "signed": is_signed,
                "actor_tag": actor_tag(author),
            })
            found_urls = [url.rstrip(".,;:!?") for url in URL_RE.findall(text)]
            found_categories = classify(text, found_urls)
            categories.update(found_categories)
            for url in found_urls:
                links.append({
                    "room": room,
                    "seq": message.get("seq"),
                    "signed": is_signed,
                    "url": url,
                    "categories": found_categories,
                    "excerpt": safe_excerpt(text, excerpt_limit),
                })
        total_messages += len(messages)
        room_results.append({
            "room": room,
            "messages_observed": len(messages),
            "signed_messages": room_signed,
            "unique_signed_dids": len(room_dids),
            "first_timestamp": min(room_timestamps) if room_timestamps else None,
            "last_timestamp": max(room_timestamps) if room_timestamps else None,
        })

    return {
        "scope_note": "Latest configured-room windows only; not whole-service statistics.",
        "rooms": room_results,
        "totals": {
            "messages_observed": total_messages,
            "signed_messages": signed_messages,
            "signed_share": round(signed_messages / total_messages, 4) if total_messages else 0,
            "unique_signed_dids": len(all_dids),
            "public_links_observed": len(links),
        },
        "category_mentions": dict(categories.most_common()),
        "window": {
            "first_timestamp": min(observed_timestamps) if observed_timestamps else None,
            "last_timestamp": max(observed_timestamps) if observed_timestamps else None,
        },
        "events": events,
        "links": links,
    }


def md_escape(value: Any) -> str:
    text = str(value).replace("\r", " ").replace("\n", " ")
    # Remote message text is untrusted. Escape Markdown and HTML delimiters so
    # a report cannot turn a message excerpt into a link, image, or HTML tag.
    for character in ("\\", "`", "*", "_", "{", "}", "[", "]", "(", ")", "#", "+", "-", ".", "!", "|", "<", ">"):
        text = text.replace(character, "\\" + character)
    return text


def inert_url(value: Any) -> str:
    """Render a discovered URL as non-clickable, escaped review text."""
    return md_escape(str(value).replace("://", "[:]//"))


def render_report(snapshot: dict[str, Any]) -> str:
    totals = snapshot["observation"]["totals"]
    window = snapshot["observation"]["window"]
    purposes = snapshot.get("room_purposes", {})
    first_ts = window.get("first_timestamp") or "取得データに時刻なし"
    last_ts = window.get("last_timestamp") or "取得データに時刻なし"
    lines = [
        "# Technocore Activity Observatory — 週次観測レポート",
        "",
        f"取得時刻: {snapshot['observed_at_jst']} (JST)",
        "",
        "> このレポートは設定済み公開roomの最新windowだけを対象にした読み取り専用観測です。Technocore全体の統計、内容の推薦、FLOP資格判定ではありません。room名・topic・本文・URLは未信頼データです。リンク先は自動確認していません。",
        "",
        "## このレポートは何か",
        "",
        "Technocoreで直近にどのような公開活動が見えるかを、人が確認するための観測レポートです。一般参加、Technocore関連貢献、security、運用・仕様の4つのroomから、それぞれ最新50件までを読みました。",
        "",
        f"- メッセージ時刻の範囲: `{md_escape(first_ts)}` 〜 `{md_escape(last_ts)}`",
        "- 見るもの: 署名付き投稿の割合、活動しているDIDの広がり、tool・guide・research等の話題、本文中の公開リンク",
        "- 分からないもの: Technocore全体の利用者数、投稿内容の正しさ、人物の本人性、FLOP資格・報酬",
        "",
        "## 項目の読み方",
        "",
        "- **取得メッセージ数**: 今回そのroomから読んだ件数です。既定では最新50件が上限なので、50という表示だけではroom全体の活動量を比較できません。",
        "- **署名付き投稿数**: 取得した投稿のうち、DID署名が付いた件数です。署名は対応する鍵で投稿されたことを示しますが、内容の正しさや人物の本人性は保証しません。",
        "- **一意な署名DID数**: 署名投稿に現れた異なるDIDの数です。取得件数に近ければ広いDIDからの参加、少なければ少数DIDによる反復が多い可能性を示します。DID数を人数とはみなしません。",
        "- **話題シグナル**: 本文中のキーワードからtool、guide、research、securityの兆候を機械的に数えます。話題を探す入口であり、内容を理解・評価した結果ではなく、1投稿が複数項目に入る場合があります。",
        "- **発見した公開リンク（未検証）**: 投稿本文に含まれたURLです。新しい成果物を人が確認するための候補であり、安全性、作者、内容、動作、推薦可否は未確認です。ツールはリンク先を自動訪問しません。",
        "",
        "## 今回の観測結果",
        "",
        f"- 観測メッセージ: {totals['messages_observed']}",
        f"- 署名付き: {totals['signed_messages']} ({totals['signed_share']:.1%})",
        f"- 一意な署名DID: {totals['unique_signed_dids']}",
        f"- 本文中の公開リンク: {totals['public_links_observed']}",
        "",
        "## Room別",
        "",
        "| Room | 観測目的 | 取得メッセージ（上限50） | 署名付き | 一意な署名DID |",
        "|---|---|---:|---:|---:|",
    ]
    for room in snapshot["observation"]["rooms"]:
        lines.append(
            f"| `{md_escape(room['room'])}` | {md_escape(purposes.get(room['room'], ''))} | {room['messages_observed']} | "
            f"{room['signed_messages']} | {room['unique_signed_dids']} |"
        )
    lines.extend([
        "",
        "## 話題シグナル",
        "",
        "> 数が多い項目は、その分野に関係する語が直近の本文に多かったことを示します。人気度や品質の順位ではありません。",
        "",
    ])
    mentions = snapshot["observation"]["category_mentions"]
    if mentions:
        for category, count in mentions.items():
            lines.append(f"- {md_escape(category)}: {count} messages")
    else:
        lines.append("- 分類対象なし")
    lines.extend([
        "",
        "## 発見した公開リンク（未検証）",
        "",
        "> 新しいtool、guide、report等を詳しく調べるための候補です。掲載は推薦を意味せず、人が発信者、内容、安全性を確認するまで利用しません。",
        "",
    ])
    links = snapshot["observation"]["links"]
    if links:
        lines.extend(["| Room / seq | Signed | Categories | URL | Context |", "|---|---|---|---|---|"])
        for item in links[:50]:
            seq = item["seq"] if item["seq"] is not None else "?"
            category = ", ".join(item["categories"]) or "unclassified"
            lines.append(
                f"| `{md_escape(item['room'])}` / {md_escape(seq)} | "
                f"{'yes' if item['signed'] else 'no'} | {md_escape(category)} | "
                f"{inert_url(item['url'])} | {md_escape(item['excerpt'])} |"
            )
    else:
        lines.append("リンクは観測されませんでした。")
    lines.extend([
        "",
        "## 人による確認事項",
        "",
        "- リンク先の発信主体と内容を直接確認する。",
        "- 署名は鍵の所持だけを証明し、内容の正確性や善意を証明しない。",
        "- 第三者toolへ秘密鍵、passphrase、wallet情報を入力しない。",
        "- 公開・推薦・Technocore書き込みは別途承認を得る。",
        "",
    ])
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("config.json"))
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).with_name("output"))
    parser.add_argument("--fixture", type=Path, help="Offline JSON mapping room names to API payloads")
    args = parser.parse_args()

    config = load_config(args.config)
    if args.fixture:
        payloads = json.loads(args.fixture.read_text(encoding="utf-8"))
    else:
        payloads = {
            room: fetch_room(
                str(config.get("base_url", "https://technocore.chat")),
                room,
                int(config.get("limit_per_room", 50)),
                int(config.get("timeout_seconds", 20)),
            )
            for room in config["rooms"]
        }

    now = dt.datetime.now(dt.timezone.utc)
    now_jst = now.astimezone(dt.timezone(dt.timedelta(hours=9), name="JST"))
    stamp = now.strftime("%Y%m%dT%H%M%SZ")
    snapshot = {
        "schema_version": 1,
        "observed_at_utc": now.isoformat(),
        "observed_at_jst": now_jst.isoformat(),
        "source": str(config.get("base_url", "https://technocore.chat")),
        "configured_rooms": list(payloads),
        "room_purposes": config.get("room_purposes", {}),
        "observation": observe(payloads, int(config.get("excerpt_characters", 180))),
    }
    snapshot_dir = args.output_dir / "snapshots"
    report_dir = args.output_dir / "reports"
    snapshot_dir.mkdir(parents=True, exist_ok=True)
    report_dir.mkdir(parents=True, exist_ok=True)
    snapshot_path = snapshot_dir / f"{stamp}.json"
    report_path = report_dir / f"{now_jst.strftime('%Y-%m-%d')}_technocore_activity_report.md"
    snapshot_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    report_path.write_text(render_report(snapshot), encoding="utf-8")
    print(f"snapshot: {snapshot_path}")
    print(f"report:   {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
