# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

This repository is the Japanese translation of "The Rust Programming Language" book. It uses [mdBook](https://github.com/rust-lang-nursery/mdBook) to render Markdown source files into HTML.

## Commands

### Build and test

```bash
mdbook build             # Build the book to docs/
mdbook build -d tmp/out  # Build to a custom directory
mdbook test              # Run doctests on all code listings in the book
```

### Linting

```bash
cargo run --bin lfp src  # Check that file:// URLs in markdown use /projects/ prefix
```

### Release listings

```bash
cargo run --bin release_listings  # Generate tmp/listings.tar.gz for GitHub Releases
```

### Comparing rendered output

```bash
mdbook build -d tmp/book-before  # Snapshot before a change
# (apply changes)
mdbook build -d tmp/book-after
./tools/megadiff.sh              # Diff the two builds
```

### Run a single tool test

```bash
cargo test --bin lfp             # Run tests for a specific tool binary
```

## Architecture

### Source files (`src/`)

Markdown files following `chXX-YY-short-name.md` naming. `SUMMARY.md` is the table of contents. Each file has a pattern where the English original is commented out with `<!-- -->` and the Japanese translation follows below.

### Code listings (`listings/`)

Full Cargo projects for each code example. Subdirectory per chapter (`ch02-guessing-game-tutorial/`), then:
- `listing-[ch]-[num]/` — numbered listings shown in the book
- `no-listing-[num]-[description]/` — unnumbered code snippets
- `output-only-[num]-[description]/` — listings used only for showing compiler output

Code is embedded in markdown using:
- `{{#rustdoc_include path/to/file.rs:anchor}}` — for Rust (also runs `mdbook test`)
- `{{#include path/to/file}}` — for non-Rust content or output

Anchor markers in source: `// ANCHOR: name` and `// ANCHOR_END: name`.

### Tools (`tools/src/bin/`)

Rust utility binaries for book maintenance:
- `lfp` — lints markdown for non-standard `file://` URLs (must use `file:///projects/`)
- `concat_chapters` — concatenates chapters
- `release_listings` — packages all listings into a tarball
- `nostarch.sh` / `link2print` — produce No Starch Press markdown format

### Output (`docs/`)

Generated HTML served as GitHub Pages. Do not edit directly.

## Translation conventions

See `TranslationTable.md` for the authoritative English→Japanese term mapping. Key principles:
- Katakana terms that feel natural are kept as katakana
- Trailing long-vowel mark `ー` is dropped for katakana of 3+ mora (JIS Z 8301)
- Syntax keywords (e.g., `let`, `fn`, `match`) stay in ASCII
