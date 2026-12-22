<div align="center">

# 👻 Snapchat Public Stories Downloader

Download public Snapchat stories directly from the command line.

[![PyPI](https://img.shields.io/pypi/v/snapchat-dl.svg)](https://pypi.org/project/snapchat-dl/)
[![Python](https://img.shields.io/pypi/pyversions/snapchat-dl)](https://pypi.org/project/snapchat-dl/)
[![Wheel](https://img.shields.io/pypi/wheel/snapchat-dl)](https://pypi.org/project/snapchat-dl/)
[![Downloads](https://static.pepy.tech/badge/snapchat-dl)](https://pepy.tech/project/snapchat-dl)
<br>
[![CI](https://img.shields.io/github/actions/workflow/status/skyme5/snapchat-dl/continuous-integration-pip.yml)](https://github.com/skyme5/snapchat-dl/actions)
[![Coverage](https://img.shields.io/codecov/c/github/skyme5/snapchat-dl)](https://codecov.io/gh/skyme5/snapchat-dl)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

[Features](#features) · [Installation](#installation) · [Usage](#usage) · [Output](#output-structure) · [License](#license)

</div>

---

## Features

- **Public story downloads** — fetch stories from one or many usernames
- **Watch mode** — periodically poll accounts for new uploads
- **Batch & directory scans** — load usernames from a file or existing folders
- **Metadata dumps** — optionally save story payloads as `.json` sidecars
- **Concurrent transfers** — worker pool with configurable sleep intervals
- **Clipboard helper** — detect and queue Snapchat story links

---

## Installation

pip install git+https://github.com/RoyNederland/snapchat-dl.git

> **Tip:** On Linux/macOS or PEP 668 environments, prefer `pipx` or a virtual environment (`--user` is also an option for plain `pip`).

---

## Quick Start

- Single account: `snapchat-dl username`
- Multiple accounts: `snapchat-dl user1 user2 user3`
- Watch for new stories: `snapchat-dl -u username`
- Save story metadata as JSON: `snapchat-dl -d username`

---

## Usage

usage: snapchat-dl [-h] [-c | -u] [-i BATCH_FILENAME] [-P DIRECTORY_PREFIX] [-s] [-d] [-l MAX_NUM_STORY] [-j MAX_WORKERS] [-t INTERVAL] [--sleep-interval INTERVAL] [-q] [username [username ...]]

| Flag | Type | Description |
| :--- | :--- | :--- |
| `username` | positional | One or more usernames to download |
| `-h, --help` | flag | Show help message and exit |
| `-c, --scan-clipboard` | flag | Scan clipboard for Snapchat story links |
| `-u, --check-for-update` | flag | Periodically check for new stories |
| `-i, --batch-file` | path | Read usernames from a file |
| `-P, --directory-prefix` | path | Base output directory |
| `-s, --scan-from-prefix` | flag | Infer usernames from existing folder names |
| `-d, --dump-json` | flag | Save metadata alongside media |
| `-l, --limit-story` | int | Cap how many stories are downloaded |
| `-j, --max-concurrent-downloads` | int | Number of worker threads |
| `-t, --update-interval` | seconds | Polling interval for `-u` |
| `--sleep-interval` | seconds | Delay between download requests |
| `-q, --quiet` | flag | Suppress non-error logs |

---

## Examples

| Goal | Command |
| :--- | :--- |
| Single public account | `snapchat-dl nasa` |
| Batch file | `snapchat-dl -i usernames.txt` |
| Cap story count | `snapchat-dl -l 5 username` |
| Custom output folder | `snapchat-dl -P ./downloads username` |

---

## Output Structure

- `<directory_prefix>/<username>/Images/2026-12-22_21-00-00_<snap_id>.jpg`
- `<directory_prefix>/<username>/Images/2026-12-22_21-00-00_<snap_id>.jpg.json` (when `-d` / `dump_json=True`)
- `<directory_prefix>/<username>/Videos/2026-12-22_21-00-00_<snap_id>.mp4`
- `<directory_prefix>/<username>/Videos/2026-12-22_21-00-00_<snap_id>.mp4.json` (when `-d` / `dump_json=True`)

---

## License

Released under the [MIT License](LICENSE).

> **Disclaimer:** For educational and archival use only. Respect Snapchat's Terms of Service and applicable content rights.
