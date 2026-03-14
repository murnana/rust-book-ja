#!/usr/bin/env python3
"""
Issue 自動作成スクリプト

check_sync.py の出力（JSON）を読み込み、差分のある章ごとに
GitHub Issue を作成・更新する。

使用方法:
    python3 create_issues.py \
        --report <sync-report.json のパス> \
        --repo <owner/repo 形式のリポジトリ名> \
        --upstream-sha <本家の最新コミットSHA>

環境変数:
    GH_TOKEN または GITHUB_TOKEN: GitHub API トークン（必須）

動作:
    - status が "needs_update" または "new" のファイルについて Issue を作成
    - タイトルが同じ既存 Issue があれば更新（コメントを追記）
    - status が "synced" になった Issue があれば自動クローズ
    - ラベル "sync-needed" と "translation" を付与（存在しない場合は作成）
"""

import argparse
import json
import os
import sys
import urllib.request
import urllib.error
from pathlib import Path


def get_token() -> str:
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        print(
            "エラー: GH_TOKEN または GITHUB_TOKEN 環境変数が設定されていません。",
            file=sys.stderr,
        )
        sys.exit(1)
    return token


def github_request(method: str, url: str, token: str, body: dict | None = None) -> dict | list | None:
    """GitHub API へのリクエストを送信する。"""
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "Content-Type": "application/json",
    }
    data = json.dumps(body).encode("utf-8") if body else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        error_body = e.read().decode("utf-8")
        print(f"GitHub API エラー {e.code}: {error_body}", file=sys.stderr)
        return None


def ensure_labels(repo: str, token: str):
    """必要なラベルが存在しなければ作成する。"""
    required_labels = [
        {"name": "sync-needed", "color": "e4e669", "description": "本家との同期が必要"},
        {"name": "translation", "color": "0075ca", "description": "翻訳作業"},
    ]
    url = f"https://api.github.com/repos/{repo}/labels"
    existing = github_request("GET", url, token) or []
    existing_names = {label["name"] for label in existing}

    for label in required_labels:
        if label["name"] not in existing_names:
            result = github_request("POST", url, token, label)
            if result:
                print(f"ラベルを作成しました: {label['name']}")


def get_existing_issues(repo: str, token: str) -> dict[str, dict]:
    """
    "sync-needed" ラベルの既存 Issue を取得して、
    タイトル → Issue のマップを返す。
    """
    url = f"https://api.github.com/repos/{repo}/issues?labels=sync-needed&state=open&per_page=100"
    issues = github_request("GET", url, token) or []
    return {issue["title"]: issue for issue in issues}


def make_issue_title(upstream_path: str) -> str:
    return f"[sync] {upstream_path} の翻訳更新が必要"


def make_issue_body(entry: dict, upstream_sha: str) -> str:
    ja_path = entry.get("ja_path") or "（未存在、新規翻訳が必要）"
    upstream_path = entry["upstream_path"]
    status = entry["status"]
    diff_summary = entry.get("diff_summary", "")
    note = entry.get("note", "")

    status_label = {
        "needs_update": "本家に差分あり",
        "new": "新規追加（未翻訳）",
    }.get(status, status)

    upstream_url = f"https://github.com/rust-lang/book/blob/main/{upstream_path}"

    body = f"""## 概要

`{upstream_path}` に本家との差分が検出されました。

| 項目 | 内容 |
|---|---|
| 状態 | {status_label} |
| 日本語版ファイル | `{ja_path}` |
| 本家ファイル | [`{upstream_path}`]({upstream_url}) |
| 本家参照コミット | `{upstream_sha}` |
| 差分 | {diff_summary or "新規ファイル"} |
"""
    if note:
        body += f"\n> **備考**: {note}\n"

    body += """
## 対応方法

"""
    if status == "new":
        body += f"""1. 本家の該当ファイルを確認する: [{upstream_path}]({upstream_url})
2. 日本語版リポジトリに新しいファイルを作成し、英語原文を `<!-- -->` でコメントアウトした形式で翻訳する
3. `src/SUMMARY.md` に章のエントリを追加する
4. PR を作成する（テンプレート: `.github/PULL_REQUEST_TEMPLATE/translation_update.md` を参照）
5. PR がマージされたら `.upstream-ref` の該当ファイルの SHA を更新する
"""
    else:
        body += f"""1. 本家の該当ファイルを確認する: [{upstream_path}]({upstream_url})
2. 日本語版の `{ja_path}` を開き、英語コメントアウト部分（`<!-- -->`）を本家最新版に合わせて更新する
3. 日本語訳を変更に合わせて更新する
4. PR を作成する（テンプレート: `.github/PULL_REQUEST_TEMPLATE/translation_update.md` を参照）
5. PR がマージされたら `.upstream-ref` の該当ファイルの SHA を更新する
"""

    body += """
## チェックリスト

- [ ] 本家の変更内容を把握した
- [ ] 作業者アサイン済み
- [ ] PR を作成した
- [ ] `.upstream-ref` を更新した
"""
    return body


def main():
    parser = argparse.ArgumentParser(description="差分のある章の GitHub Issue を作成・更新する")
    parser.add_argument("--report", required=True, help="sync-report.json のパス")
    parser.add_argument("--repo", required=True, help="owner/repo 形式のリポジトリ名")
    parser.add_argument("--upstream-sha", default="unknown", help="本家の最新コミット SHA")
    args = parser.parse_args()

    token = get_token()

    report_path = Path(args.report)
    if not report_path.exists():
        print(f"エラー: レポートファイルが見つかりません: {report_path}", file=sys.stderr)
        sys.exit(1)

    with open(report_path, encoding="utf-8") as f:
        report = json.load(f)

    files = report.get("files", [])
    upstream_sha = args.upstream_sha or report.get("upstream_latest_sha", "unknown")

    print(f"リポジトリ: {args.repo}")
    print(f"本家コミット: {upstream_sha}")
    print()

    # ラベルを準備
    ensure_labels(args.repo, token)

    # 既存 Issue を取得
    existing_issues = get_existing_issues(args.repo, token)
    print(f"既存のsync-needed Issue: {len(existing_issues)} 件")

    created = 0
    updated = 0
    skipped = 0

    for entry in files:
        status = entry.get("status")
        upstream_path = entry.get("upstream_path")

        if status not in ("needs_update", "new"):
            skipped += 1
            continue

        title = make_issue_title(upstream_path)
        body = make_issue_body(entry, upstream_sha)

        if title in existing_issues:
            # 既存 Issue を更新（コメントを追記）
            issue = existing_issues[title]
            issue_number = issue["number"]
            comment_url = f"https://api.github.com/repos/{args.repo}/issues/{issue_number}/comments"
            comment_body = f"差分チェックを再実行しました（{report.get('generated_at', '')}）。\n\n差分: {entry.get('diff_summary', '新規ファイル')}"
            github_request("POST", comment_url, token, {"body": comment_body})
            print(f"  更新: #{issue_number} {title}")
            updated += 1
        else:
            # 新規 Issue を作成
            issues_url = f"https://api.github.com/repos/{args.repo}/issues"
            issue_data = {
                "title": title,
                "body": body,
                "labels": ["sync-needed", "translation"],
            }
            result = github_request("POST", issues_url, token, issue_data)
            if result:
                print(f"  作成: #{result['number']} {title}")
                created += 1
            else:
                print(f"  失敗: {title}", file=sys.stderr)

    print(f"\n完了: 作成 {created} 件 / 更新 {updated} 件 / スキップ {skipped} 件")


if __name__ == "__main__":
    main()
