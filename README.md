# Hugging Face Top Assets CLI

[![Python](https://img.shields.io/badge/Python-3.9%2B-blue.svg)](https://www.python.org/)
[![Hugging Face](https://img.shields.io/badge/Hugging%20Face-Hub-black.svg?logo=huggingface&logoColor=white)](https://huggingface.co/)

A small command-line tool that queries the public Hugging Face Hub API and prints:

- Top 10 **most-downloaded models**
- Top 10 **most-downloaded datasets**
- Top 10 **most-liked Spaces**

Results are shown as neat Markdown-style tables, optionally filtered to only include repositories that were **created or updated in the last _N_ days**.

---

## Features

- Uses the official public Hugging Face Hub REST API
- No authentication required for public data (optional token support for higher rate limits)
- Markdown-style tabular output:
  - Models: `| Model | Likes | Downloads |`
  - Datasets: `| Dataset | Likes | Downloads |`
  - Spaces: `| Space | Likes |`
- Time filter:
  - `--days N` (default: `90`)
  - `--time-mode` can be `created`, `updated`, `either`, or `none`

---

## Requirements

- Python **3.9+**
- `requests` library

Install dependencies:

```bash
pip install requests
```

---

## Installation

Clone or copy this script into a file, for example:

```bash
git clone https://github.com/hlosukwakha/hf-top-assets.git
cd hf-top-assets
```

Save the script as:

```bash
hf_top_assets.py
```

Make it executable (optional, on Unix-like systems):

```bash
chmod +x hf_top_assets.py
```

---

## Configuration (optional)

If you hit rate limits or want authenticated calls, you can export a Hugging Face token:

```bash
export HF_TOKEN="hf_your_token_here"
# or
export HUGGING_FACE_HUB_TOKEN="hf_your_token_here"
```

The script will automatically pick up either of these environment variables if set.

---

## How to Use

### Basic usage

Show top 10 models, datasets and spaces created or updated in the last **90 days** (default):

```bash
python hf_top_assets.py
```

### Change the time window

Only include repos from the last **30 days**:

```bash
python hf_top_assets.py --days 30
```

Disable the time filter entirely:

```bash
python hf_top_assets.py --time-mode none
```

### Choose what timestamp to filter on

Use only the **creation** timestamp:

```bash
python hf_top_assets.py --days 60 --time-mode created
```

Use only the **last updated** timestamp:

```bash
python hf_top_assets.py --days 60 --time-mode updated
```

Use **either** created or updated timestamp (default):

```bash
python hf_top_assets.py --days 90 --time-mode either
```

### Example output (trimmed)

```text
1. Models (created or updated in the last 90 days)

Top Models

| Model                          | Likes | Downloads |
| ------------------------------ | ----- | --------- |
| meta-llama/Llama-3-70B        | 5,432 | 123,456   |
| mistralai/Mistral-7B-Instruct | 4,210 | 110,987   |
...

2. Datasets (created or updated in the last 90 days)

Top Datasets

| Dataset                         | Likes | Downloads |
| ------------------------------ | ----- | --------- |
| openai/gsm8k                   | 2,345 | 98,765    |
...

3. Spaces (created or updated in the last 90 days)

Top Spaces

| Space                          | Likes |
| ----------------------------- | ----- |
| username/awesome-space        | 1,234 |
...
```

---

## License

MIT (or your preferred license). Update this section as needed.
