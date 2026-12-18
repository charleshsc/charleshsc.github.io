"""Collect citation counts from the public Google Scholar author profile."""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup


def profile_id():
    configured_id = os.getenv("GOOGLE_SCHOLAR_ID")
    if configured_id:
        return configured_id
    site_config = Path(__file__).resolve().parents[1] / "_config.yml"
    match = re.search(
        r"(?m)^\s*googlescholar\s*:\s*[\"']?https://scholar\.google\.com/citations\?([^\s\"']+)",
        site_config.read_text(encoding="utf-8"),
    )
    return parse_qs(match[1]).get("user", [""])[0] if match else ""


def read_profile(author_id):
    publications = {}
    citedby = None
    page_start = 0
    while True:
        params = urlencode({
            "user": author_id, "hl": "en", "cstart": page_start, "pagesize": 100,
        })
        request = Request("https://scholar.google.com/citations?" + params)
        with urlopen(request, timeout=25) as response:
            page = BeautifulSoup(response.read(), "html.parser", from_encoding=response.headers.get_content_charset())

        if citedby is None:
            total = page.select_one("#gsc_rsb_st tbody tr .gsc_rsb_std")
            if total is None:
                raise ValueError("Google Scholar did not return a public citation profile")
            citedby = int(total.get_text(strip=True).replace(",", ""))

        rows = page.select("#gsc_a_b .gsc_a_tr")
        if not rows:
            raise ValueError("Google Scholar returned no publication rows")
        for row in rows:
            title = row.select_one(".gsc_a_at")
            count = row.select_one(".gsc_a_c .gsc_a_ac")
            if title is None or count is None:
                raise ValueError("Google Scholar returned an incomplete publication row")
            paper_id = parse_qs(urlsplit(title["href"]).query).get("citation_for_view", [""])[0]
            if not paper_id.startswith(author_id + ":") or paper_id in publications:
                raise ValueError("Invalid or duplicate Google Scholar publication ID")
            publications[paper_id] = {
                "bib": {"title": title.get_text(" ", strip=True)},
                "num_citations": int(count.get_text(strip=True).replace(",", "") or "0"),
            }

        more = page.select_one("#gsc_bpf_more")
        if more is None or more.has_attr("disabled"):
            return {
                "citedby": citedby,
                "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "publications": publications,
            }
        page_start += len(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent / "results")
    output = parser.parse_args().output
    author_id = profile_id()
    if not re.fullmatch(r"[A-Za-z0-9_-]{12}", author_id):
        raise SystemExit("Set GOOGLE_SCHOLAR_ID or author.googlescholar to a public Scholar profile.")

    data = read_profile(author_id)
    output.mkdir(parents=True, exist_ok=True)
    (output / "gs_data.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Fetched {data['citedby']} citations and {len(data['publications'])} publications.")


if __name__ == "__main__":
    main()
