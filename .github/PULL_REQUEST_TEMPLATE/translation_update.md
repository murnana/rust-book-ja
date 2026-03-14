## 翻訳更新の概要

対象ファイル: `src/chXX-YY-*.md`
本家の参照コミット: `rust-lang/book@XXXXXXXX`

## 変更内容

- [ ] 英語コメントアウト部分（`<!-- -->`）を本家最新版に更新した
- [ ] 日本語訳を英語コメントアウトの変更に合わせて更新した
- [ ] `TranslationTable.md` の対訳表に従って翻訳している
- [ ] コードリスト（`listings/`）の変更がある場合は対応した

## 本家との差分

<!--
  本家の変更点を簡潔に記述してください
  例: "エラーメッセージの文言が変更された"
      "新しいサンプルコードが追加された"
      "章の構成が変わり、節が追加された"
-->

## 確認事項

- [ ] `mdbook build` が成功する
- [ ] `mdbook test` が成功する（コード例がある場合）
- [ ] `cargo run --bin lfp src` がエラーなく通過する

## `.upstream-ref` の更新

翻訳完了後、`.upstream-ref` の該当ファイルのコミット SHA を更新してください:

```yaml
# 更新前
src/chXX-YY-*.md: "19c40bfd2d57641d962f3119a1c343355f1b3c5e"

# 更新後（本家の参照コミットに合わせる）
src/chXX-YY-*.md: "XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX"
```

## 関連 Issue

Closes #（sync-check が自動作成した Issue 番号）
