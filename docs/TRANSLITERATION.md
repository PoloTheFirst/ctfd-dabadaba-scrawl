<p align="center"><img src="ui/ctfd-dabadaba-scrawl-logo.png" width="44" height="44" alt="Manuscript with an export arrow"></p>

<h1 align="center">Bijective Cross-Platform Character Transliteration Specification</h1>

<p align="center"><a href="../README.md">CTFd Dabadaba Scrawl</a> · <a href="README.md">Guides</a> · <a href="STATUS.md">Release guide</a> · <a href="VERSIONS.md">Versions</a></p>

`src/ctfd_scrawl/transliteration.py` implements a **100% lossless, reversible (bijective)** character transliteration mapping so CTFd category names, challenge titles, and attachment filenames survive **Linux**, **Windows (NTFS/exFAT)**, and **Discord** without silent character loss or path collisions.

## 1. Bijective Mapping Table (`encode_bijective` <-> `decode_bijective`)

- **Dedicated Escape Character (`ESC`):** `␛` (`U+241B`, SYMBOL FOR ESCAPE).
- **Substitute Set (`S_SUB`):** `／` `＼` `：` `＊` `？` `＂` `＜` `＞` `｜` `．` `␣` (11 Unicode symbols).
- **Windows Reserved Device Stems (`WIN_RESERVED`):** `CON`, `PRN`, `AUX`, `NUL`, `COM1`–`COM9`, `LPT1`–`LPT9` (case-insensitive, bare or before the first `.` after trimming trailing spaces in the stem).

| Category | Source Input | Encoded Output | Reversal Rule |
| :--- | :--- | :--- | :--- |
| **Empty String** | `""` | `␛E` | Exact match `␛E` -> `""` |
| **Literal Escape Char** | `␛` (`U+241B`) | `␛␛` | `␛␛` -> `␛` |
| **Forbidden Path/FS Chars** | `/` `\` `:` `*` `?` `"` `<` `>` `\|` | `／` `＼` `：` `＊` `？` `＂` `＜` `＞` `｜` (`U+FF0F`, `FF3C`, `FF1A`, `FF0A`, `FF1F`, `FF02`, `FF1C`, `FF1E`, `FF5C`) | Unescaped fullwidth char -> original ASCII char |
| **ASCII Control Bytes** | `0x00`–`0x1F`, `0x7F` | `␛HH` (2 uppercase hex digits, e.g., `␛00`, `␛0A`, `␛7F`) | `␛` + valid control-byte hex -> `chr(0xHH)` |
| **Literal Substitute Chars** | Literal `／` `＼` `：` `＊` `？` `＂` `＜` `＞` `｜` `．` `␣` in source | `␛` + literal char (e.g., `␛／`, `␛．`, `␛␣`) | `␛` + substitute char -> literal substitute char |
| **Windows Trailing Edge Cases** | Contiguous trailing `.` (`U+002E`) and/or ASCII space ` ` (`U+0020`) (also neutralizes POSIX `.` and `..`) | Each trailing `.` -> `．` (`U+FF0E`); each trailing ` ` -> `␣` (`U+2423`) | Unescaped `．` -> `.`; unescaped `␣` -> ` ` |
| **Windows Reserved Names** | `CON`, `PRN`, `AUX`, `NUL`, `COM1`–`COM9`, `LPT1`–`LPT9` (bare or `<STEM>.ext` / `<STEM> .ext`) | Prefix `␛W` (e.g., `CON` -> `␛WCON`, `aux.tar.gz` -> `␛Waux.tar.gz`) | Strip leading `␛W` when decoded stem is in `WIN_RESERVED` |

## 2. Reversibility Invariants

1. **Disjoint Escape Namespace:** In Step 1 (character encoding), an unescaped `␛` is only ever followed by `␛`, a member of `S_SUB`, or a two-digit control-byte hex pair (`00`–`1F` or `7F`, beginning with `0`, `1`, or `7`). Neither `E` nor `W` can follow an unescaped `␛` in Step 1 output, making `␛E` (empty sentinel) and leading `␛W` (Windows reserved marker) strictly unambiguous (`encode_bijective("␛WCON") == "␛␛WCON"`).
2. **Disjoint Trailing Encoding:** Step 1 escapes every literal `．` and `␣` as `␛．` and `␛␣`. Every unescaped `．` or `␣` therefore represents a trailing ASCII `.` or ` ` converted in Step 2.
3. **POSIX `.` and `..` Safety:** `.` encodes to `．` and `..` encodes to `．．`, preventing dot-directory traversal without a special case.
4. **Strict Rejection on Decode:** `decode_bijective` raises `ValueError` on raw forbidden characters, raw control bytes, malformed `␛` sequences, or invalid `␛W` prefixes.

## 3. UTF-8 Component Length Guard (`max_bytes = 240`)

`safe_path_component(raw, max_bytes=240, preserve_extension=False)` applies `encode_bijective(raw)` first:
- If UTF-8 byte length is `<= 240`: returned verbatim (100% lossless and directly reversible via `decode_bijective`).
- If UTF-8 byte length is `> 240`: truncated cleanly on a complete Unicode/escape-token boundary with a deterministic `~<sha256(raw)[:12]>` suffix (preserving compound extensions like `.tar.gz`, `.tar.xz`, `.tar.bz2`, `.tar.zst` or single `.ext <= 32` bytes when `preserve_extension=True`) so total UTF-8 length never exceeds `240` bytes. The full original name is always preserved in `README.md`.

## 4. Discord Compatibility Helpers (`src/ctfd_scrawl/discord_compat.py`)

- `discord_attachment_filename(name, max_len=100)`: Guarantees ASCII `[A-Za-z0-9._-]` filenames that pass Discord upload validation cleanly without silent character stripping; whenever normalization changes characters, appends a deterministic `_<sha256[:8]>` disambiguator before the extension.
- `format_discord_thread_name(category, challenge)`: Lowercase, `<= 100` chars, clean `category - challenge_name` format.
- `format_discord_channel_name(category, challenge)`: Lowercase `[a-z0-9-_]`, `<= 100` chars, hyphenated Discord text-channel slug.
- `escape_discord_markdown(text)`: Escapes `\`, `*`, `_`, `~`, `` ` ``, `|`, and `>` in order so Discord renders raw text literally.
