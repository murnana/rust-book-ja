#!/usr/bin/env python3
"""
差分計算スクリプト

本家（rust-lang/book）のベースコミット時点と最新版を比較し、
各ファイルの更新状況を JSON 形式で出力する。

使用方法:
    python3 check_sync.py \
        --base <ベースコミット時点のsrcディレクトリ> \
        --latest <最新版のsrcディレクトリ> \
        --mapping <.upstream-mapping.ymlのパス> \
        --output <出力JSONのパス>

出力形式:
    {
      "generated_at": "ISO8601日時",
      "upstream_latest_sha": "コミットSHA",
      "files": [
        {
          "ja_path": "src/ch01-00-getting-started.md" or null,
          "upstream_path": "src/ch01-00-getting-started.md",
          "status": "synced" | "needs_update" | "new",
          "diff_lines": 42,
          "diff_summary": "+30行 / -12行",
          "note": "コメント（任意）"
        },
        ...
      ]
    }
"""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from difflib import unified_diff
from pathlib import Path

try:
    import yaml
except ImportError:
    print("エラー: PyYAML が必要です。pip install pyyaml を実行してください。", file=sys.stderr)
    sys.exit(1)


def load_mapping(mapping_path: Path) -> list[dict]:
    """
    .upstream-mapping.yml を読み込んでファイル対応表を返す。
    """
    with open(mapping_path, encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data.get("files", [])


def check_file(base_src: Path, latest_src: Path, upstream_path: str) -> dict:
    """
    本家のベース版と最新版のファイルを比較して差分情報を返す。

    Returns:
        {
            "status": "synced" | "needs_update" | "new",
            "diff_lines": int,
            "diff_summary": str,
        }
    """
    # upstream_path は "src/chXX-YY.md" 形式なので、
    # base_src / latest_src 配下の相対パスに変換する
    relative_path = upstream_path.removeprefix("src/")
    base_file = base_src / relative_path
    latest_file = latest_src / relative_path

    # 最新版に存在しないファイルは削除扱い（今回は対象外）
    if not latest_file.exists():
        return {
            "status": "deleted",
            "diff_lines": 0,
            "diff_summary": "本家から削除済み",
        }

    # ベース版に存在しないが最新版に存在する → 新規ファイル
    if not base_file.exists():
        lines = latest_file.read_text(encoding="utf-8").splitlines()
        return {
            "status": "new",
            "diff_lines": len(lines),
            "diff_summary": f"新規ファイル（約{len(lines)}行）",
        }

    # 両方存在する場合は差分を計算
    base_text = base_file.read_text(encoding="utf-8").splitlines(keepends=True)
    latest_text = latest_file.read_text(encoding="utf-8").splitlines(keepends=True)

    diff = list(unified_diff(base_text, latest_text, lineterm=""))
    if not diff:
        return {
            "status": "synced",
            "diff_lines": 0,
            "diff_summary": "",
        }

    # 追加・削除行数を集計
    added = sum(1 for line in diff if line.startswith("+") and not line.startswith("+++"))
    removed = sum(1 for line in diff if line.startswith("-") and not line.startswith("---"))
    return {
        "status": "needs_update",
        "diff_lines": added + removed,
        "diff_summary": f"+{added}行 / -{removed}行",
    }


def main():
    parser = argparse.ArgumentParser(
        description="本家との差分を計算して JSON で出力する"
    )
    parser.add_argument(
        "--base",
        required=True,
        help="ベースコミット時点の本家 src ディレクトリのパス",
    )
    parser.add_argument(
        "--latest",
        required=True,
        help="最新版の本家 src ディレクトリのパス",
    )
    parser.add_argument(
        "--mapping",
        required=True,
        help=".upstream-mapping.yml のパス",
    )
    parser.add_argument(
        "--upstream-sha",
        default="unknown",
        help="最新版の本家コミット SHA",
    )
    parser.add_argument(
        "--output",
        required=True,
        help="出力する JSON ファイルのパス",
    )
    args = parser.parse_args()

    base_src = Path(args.base)
    latest_src = Path(args.latest)
    mapping_path = Path(args.mapping)

    if not base_src.exists():
        print(f"エラー: ベースディレクトリが見つかりません: {base_src}", file=sys.stderr)
        sys.exit(1)
    if not latest_src.exists():
        print(f"エラー: 最新版ディレクトリが見つかりません: {latest_src}", file=sys.stderr)
        sys.exit(1)
    if not mapping_path.exists():
        print(f"エラー: マッピングファイルが見つかりません: {mapping_path}", file=sys.stderr)
        sys.exit(1)

    mappings = load_mapping(mapping_path)
    results = []

    for entry in mappings:
        ja_path = entry.get("ja_path")
        upstream_path = entry.get("upstream_path")
        note = entry.get("note", "")

        if upstream_path is None:
            continue

        diff_info = check_file(base_src, latest_src, upstream_path)

        # マッピングに status: new と明記されているが、
        # ベース版に存在しない場合（正常）は "new" のまま
        result = {
            "ja_path": ja_path,
            "upstream_path": upstream_path,
            "status": diff_info["status"],
            "diff_lines": diff_info["diff_lines"],
            "diff_summary": diff_info["diff_summary"],
        }
        if note:
            result["note"] = note

        results.append(result)

        status_label = {
            "synced": "同期済み",
            "needs_update": "更新が必要",
            "new": "新規追加",
            "deleted": "削除済み",
        }.get(diff_info["status"], diff_info["status"])
        print(f"  {status_label}: {upstream_path} ({diff_info['diff_summary'] or '-'})")

    output = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "upstream_latest_sha": args.upstream_sha,
        "files": results,
    }

    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    # サマリーを表示
    synced = sum(1 for r in results if r["status"] == "synced")
    needs_update = sum(1 for r in results if r["status"] == "needs_update")
    new_files = sum(1 for r in results if r["status"] == "new")
    print(f"\n合計: {len(results)} ファイル")
    print(f"  同期済み: {synced}")
    print(f"  更新が必要: {needs_update}")
    print(f"  新規追加（未翻訳）: {new_files}")
    print(f"\n結果を保存しました: {output_path}")


if __name__ == "__main__":
    main()
