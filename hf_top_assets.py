#!/usr/bin/env python3
"""
List top Hugging Face models, datasets and spaces in a neat table.

Features
--------
- Uses the public Hugging Face Hub REST API.
- Shows:
    * Top 10 most-downloaded models
    * Top 10 most-downloaded datasets
    * Top 10 most-liked Spaces
- Optional time filter: only include repos created/updated in the last N days.
"""

import argparse
import os
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Iterable, List, Optional, Sequence

import requests

BASE_URL = "https://huggingface.co"
# We fetch more than 10 so time-filtering still leaves enough candidates
DEFAULT_LIMIT = 100


def get_headers() -> Dict[str, str]:
    """Build request headers, including optional auth token."""
    headers = {"Accept": "application/json"}
    token = os.getenv("HF_TOKEN") or os.getenv("HUGGING_FACE_HUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def hf_get(path: str, params: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """Call a Hugging Face Hub API endpoint and return JSON (list of repos)."""
    url = f"{BASE_URL}{path}"
    resp = requests.get(url, params=params or {}, headers=get_headers(), timeout=30)
    resp.raise_for_status()
    data = resp.json()
    if not isinstance(data, list):
        raise ValueError(f"Unexpected response shape from {url}: {type(data)}")
    return data


def parse_ts(value: Optional[str]) -> Optional[datetime]:
    """Parse ISO-8601 timestamps like '2024-05-01T12:34:56.000Z'."""
    if not value:
        return None
    value = value.replace("Z", "+00:00")  # HF uses Z for UTC
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def is_recent(
    item: Dict[str, Any],
    *,
    days: Optional[int],
    mode: str = "either",
) -> bool:
    """
    Check if an item is recent according to createdAt / lastModified.

    mode:
        - "created": use createdAt only
        - "updated": use lastModified only
        - "either": true if *either* is within the window
        - "none": always True (no time filter)
    """
    if days is None or mode == "none":
        return True

    window = timedelta(days=days)
    now = datetime.now(timezone.utc)

    created = parse_ts(item.get("createdAt") or item.get("created_at"))
    last_mod = parse_ts(item.get("lastModified") or item.get("last_modified"))

    candidates: List[datetime] = []
    if mode == "created":
        if created:
            candidates.append(created)
    elif mode == "updated":
        if last_mod:
            candidates.append(last_mod)
    elif mode == "either":
        if created:
            candidates.append(created)
        if last_mod:
            candidates.append(last_mod)
    else:
        # unknown mode, fall back to no filter
        return True

    if not candidates:
        # If we don't have any timestamp, consider it not recent
        return False

    return any((now - ts) <= window for ts in candidates)


def take_top_recent(
    items: Sequence[Dict[str, Any]],
    *,
    n: int,
    days: Optional[int],
    mode: str = "either",
) -> List[Dict[str, Any]]:
    """From an already-sorted list, keep only recent items and return top n."""
    results: List[Dict[str, Any]] = []
    for item in items:
        if is_recent(item, days=days, mode=mode):
            results.append(item)
            if len(results) >= n:
                break
    return results


def fetch_top_models(days: Optional[int], time_mode: str) -> List[Dict[str, Any]]:
    params = {
        "sort": "downloads",  # downloads over the last 30 days
        "direction": -1,
        "limit": DEFAULT_LIMIT,
    }
    models = hf_get("/api/models", params=params)
    # Server already sorted by downloads desc, just apply time filter and truncate
    return take_top_recent(models, n=10, days=days, mode=time_mode)


def fetch_top_datasets(days: Optional[int], time_mode: str) -> List[Dict[str, Any]]:
    params = {
        "sort": "downloads",
        "direction": -1,
        "limit": DEFAULT_LIMIT,
    }
    datasets = hf_get("/api/datasets", params=params)
    return take_top_recent(datasets, n=10, days=days, mode=time_mode)


def fetch_top_spaces(days: Optional[int], time_mode: str) -> List[Dict[str, Any]]:
    params = {
        "sort": "likes",  # SpaceInfo has a `likes` field
        "direction": -1,
        "limit": DEFAULT_LIMIT,
    }
    spaces = hf_get("/api/spaces", params=params)
    # In case the API ignores the sort, re-sort locally by likes
    spaces.sort(key=lambda s: int(s.get("likes", 0) or 0), reverse=True)
    return take_top_recent(spaces, n=10, days=days, mode=time_mode)


def format_int(value: Any) -> str:
    """Format integers with thousands separator; gracefully handle None."""
    try:
        return f"{int(value):,}"
    except (TypeError, ValueError):
        return "-"


def print_markdown_table(
    title: str,
    headers: Sequence[str],
    rows: Iterable[Sequence[str]],
) -> None:
    """Pretty-print a Markdown-style table with padded columns."""
    print(title)
    print()

    rows_list = [list(map(str, r)) for r in rows]
    all_rows = [list(map(str, headers))] + rows_list
    col_widths = [
        max(len(row[i]) for row in all_rows)
        for i in range(len(headers))
    ]

    def _format_row(cells: Sequence[str]) -> str:
        return "| " + " | ".join(
            cell.ljust(col_widths[i]) for i, cell in enumerate(cells)
        ) + " |"

    # Header
    print(_format_row(headers))
    print(
        "| "
        + " | ".join("-" * col_widths[i] for i in range(len(headers)))
        + " |"
    )

    # Body
    for row in rows_list:
        print(_format_row(row))

    print()  # trailing blank line


def describe_time_filter(days: Optional[int], mode: str) -> str:
    if days is None or mode == "none" or days <= 0:
        return "(no time filter)"
    if mode == "created":
        return f"(created in the last {days} days)"
    if mode == "updated":
        return f"(updated in the last {days} days)"
    # either
    return f"(created or updated in the last {days} days)"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Show top Hugging Face models/datasets/spaces in tabular form."
    )
    parser.add_argument(
        "--days",
        type=int,
        default=90,
        help=(
            "Time window in days for 'recent' repos. "
            "Use 0 or a negative number to disable the time filter."
        ),
    )
    parser.add_argument(
        "--time-mode",
        choices=["created", "updated", "either", "none"],
        default="either",
        help=(
            "Which timestamp to use for the time filter. "
            "'none' disables the filter."
        ),
    )

    args = parser.parse_args()

    days: Optional[int] = args.days
    if args.time_mode == "none" or (days is not None and days <= 0):
        days = None

    tf_desc = describe_time_filter(days, args.time_mode)

    # Fetch data
    models = fetch_top_models(days, args.time_mode)
    datasets = fetch_top_datasets(days, args.time_mode)
    spaces = fetch_top_spaces(days, args.time_mode)

    # 1. Models
    print(f"1. Models {tf_desc}")
    model_rows = [
        [
            m.get("id", ""),
            format_int(m.get("likes")),
            format_int(m.get("downloads")),
        ]
        for m in models
    ]
    print_markdown_table("Top Models", ["Model", "Likes", "Downloads"], model_rows)

    # 2. Datasets
    print(f"2. Datasets {tf_desc}")
    dataset_rows = [
        [
            d.get("id", ""),
            format_int(d.get("likes")),
            format_int(d.get("downloads")),
        ]
        for d in datasets
    ]
    print_markdown_table(
        "Top Datasets",
        ["Dataset", "Likes", "Downloads"],
        dataset_rows,
    )

    # 3. Spaces
    print(f"3. Spaces {tf_desc}")
    space_rows = [
        [
            s.get("id", ""),
            format_int(s.get("likes")),
        ]
        for s in spaces
    ]
    print_markdown_table("Top Spaces", ["Space", "Likes"], space_rows)


if __name__ == "__main__":
    main()