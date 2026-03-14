#!/usr/bin/env python3
"""
同期状況サマリー生成スクリプト

check_sync.py の出力（JSON）を読み込み、
GitHub Actions の Job Summary に Markdown 表を出力する。

使用方法:
    python3 generate_summary.py --report <sync-report.json のパス>

出力:
    標準出力に Markdown を出力する。
    GitHub Actions では >> $GITHUB_STEP_SUMMARY にリダイレクトして使用する。
"""

import argparse
import json
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="同期状況サマリーを Markdown で出力する")
    parser.add_argument("--report", required=True, help="sync-report.json のパス")
    args = parser.parse_args()

    report_path = Path(args.report)
    if not report_path.exists():
        print(f"エラー: レポートファイルが見つかりません: {report_path}", file=sys.stderr)
        sys.exit(1)

    with open(report_path, encoding="utf-8") as f:
        report = json.load(f)

    files = report.get("files", [])
    generated_at = report.get("generated_at", "不明")
    upstream_sha = report.get("upstream_latest_sha", "不明")
    upstream_sha_short = upstream_sha[:8] if upstream_sha != "不明" else "不明"

    synced = [f for f in files if f["status"] == "synced"]
    needs_update = [f for f in files if f["status"] == "needs_update"]
    new_files = [f for f in files if f["status"] == "new"]

    print(f"## 本家との同期状況")
    print()
    print(f"最終チェック: `{generated_at}` | 本家コミット: `{upstream_sha_short}`")
    print()

    # サマリーバッジ
    total = len(files)
    synced_count = len(synced)
    needs_update_count = len(needs_update)
    new_count = len(new_files)

    print(f"| 状態 | 件数 |")
    print(f"|---|---|")
    print(f"| 同期済み | {synced_count} |")
    print(f"| 更新が必要 | {needs_update_count} |")
    print(f"| 新規翻訳が必要 | {new_count} |")
    print(f"| **合計** | **{total}** |")
    print()

    # 新規翻訳が必要なファイル
    if new_files:
        print("### 新規翻訳が必要なファイル")
        print()
        print("| 本家ファイル | 備考 |")
        print("|---|---|")
        for f in new_files:
            upstream = f["upstream_path"]
            note = f.get("note", "")
            upstream_url = f"https://github.com/rust-lang/book/blob/main/{upstream}"
            print(f"| [{upstream}]({upstream_url}) | {note} |")
        print()

    # 更新が必要なファイル
    if needs_update:
        print("### 更新が必要なファイル")
        print()
        print("| 日本語版ファイル | 本家ファイル | 差分 | 備考 |")
        print("|---|---|---|---|")
        for f in needs_update:
            ja = f.get("ja_path") or "（未存在）"
            upstream = f["upstream_path"]
            diff = f.get("diff_summary", "")
            note = f.get("note", "")
            upstream_url = f"https://github.com/rust-lang/book/blob/main/{upstream}"
            print(f"| `{ja}` | [{upstream}]({upstream_url}) | {diff} | {note} |")
        print()

    # 同期済みファイル（折りたたみ）
    if synced:
        print("<details>")
        print(f"<summary>同期済みファイル（{synced_count} 件）</summary>")
        print()
        print("| 日本語版ファイル | 本家ファイル |")
        print("|---|---|")
        for f in synced:
            ja = f.get("ja_path") or "（未存在）"
            upstream = f["upstream_path"]
            print(f"| `{ja}` | `{upstream}` |")
        print()
        print("</details>")


if __name__ == "__main__":
    main()
