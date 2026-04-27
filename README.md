# HackerCalc

It's essentially a TUI wrapper around the python interpreter, allowing you to display results
in various formats, quickly switching between common display types you might see when examining memory.
Show outputs as hex, binary, int, float, and ascii.
Quickly switch between big and little endian, signed and unsigned.
You can also switch between display as nibbles, bytes, words, dwords, and qwords.
Easily yank out desired results to the system clipboard for updating your own scripts!

## What The Project Does

- Runs as a keyboard-first TUI using Textual
- Evaluates expressions with persistent calculator state
- Shows results in multiple views at once: integer, float, binary, hex, ASCII
- Lets you switch chunking: nibble, byte, word, dword, qword
- Supports big/little endian and signed/unsigned interpretation toggles
- Keeps history and allows row-level navigation, selection, and clipboard copy
- Provides ex-style commands for quick config, status, and app control

## Why Use HackerCalc

- Faster byte-level reasoning during exploit development and protocol analysis
- Vim-style mode flow reduces mouse use and menu hunting
- Reformatting history output lets you inspect prior results in different views

## Install

Requirements:

- Python 3.13+
- `uv`

```bash
uv sync
```

## Run

```bash
uv run python main.py
```

## Usage Overview

HackerCalc has three modes:

- `command` mode (default): configuration and navigation keys
- `normal` mode: direct expression input editing
- `ex` mode: command-line style commands (for example `:set endian=little`)

Mode transitions:

- In `command`, press `i` for `normal` or `:` for `ex`
- In `normal` or `ex`, press `Escape` to return to `command`
- In `command`, `Escape` does nothing


## Keybinds

### Global / Mode Navigation

| Key | Action |
|---|---|
| `Escape` | Return to `command` mode when in `normal` or `ex` |
| `:` | Enter `ex` mode from `command` |
| `i` | Enter `normal` mode from `command` |

### Command Mode

| Key | Action |
|---|---|
| `n` | Set chunk size to nibble (4-bit) |
| `b` | Set chunk size to byte (8-bit) |
| `w` | Set chunk size to word (16-bit) |
| `d` | Set chunk size to dword (32-bit) |
| `q` | Set chunk size to qword (64-bit) |
| `e` | Toggle endianness |
| `s` | Toggle signedness |
| `c` | Clear calculator state/history/display |
| `Up` / `Down` | Move active row across history, input, and visible output rows |
| `Left` / `Right` | Move cursor on active row |
| `Shift+Left` / `Shift+Right` | Select text on active row |
| `y` | Copy selected text, or full active row if nothing is selected |
| `B` | Toggle binary output row |
| `H` | Toggle hex output row |
| `A` | Toggle ASCII output row |
| `I` | Toggle integer output row |
| `F` | Toggle float output row |
| `H` / `I` / `F` / `B` / `A` | Reformat Highlighted history output row as hex/int/float/bin/ascii |


### Normal Mode

| Key | Action |
|---|---|
| `Escape` | Return to `command` mode |

## Ex Commands

Commands can be entered with or without a leading `:`.

| Command | Action |
|---|---|
| `:clear` | Reset engine state, display config, last result, and history |
| `:mode` | Show current mode |
| `:display` | Show current display config |
| `:help` | Show command-mode key reference text |
| `:keybinds` | Show command-mode key reference text |
| `:set endian=big` | Set endianness to big |
| `:set endian=little` | Set endianness to little |
| `:set signed` | Use signed interpretation |
| `:set unsigned` | Use unsigned interpretation |
| `:q` | Quit HackerCalc |
