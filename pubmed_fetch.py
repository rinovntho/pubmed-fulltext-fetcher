"""Download abstracts, and open-access full texts where available, for a list of PubMed IDs."""
import argparse
import csv
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import requests

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"


class Client:
    """Small NCBI E-utilities client that stays within the public rate limits."""

    def __init__(self, api_key=None):
        self.api_key = api_key
        self.delay = 0.11 if api_key else 0.4  # NCBI: 10 requests/s with a key, 3 without
        self.session = requests.Session()

    def get(self, endpoint, **params):
        if self.api_key:
            params["api_key"] = self.api_key
        for attempt in range(3):
            time.sleep(self.delay * (attempt + 1))
            r = self.session.get(f"{EUTILS}/{endpoint}", params=params, timeout=30)
            if r.status_code != 429:
                break
        r.raise_for_status()
        return r

    def abstract(self, pmid):
        return self.get("efetch.fcgi", db="pubmed", id=pmid, rettype="abstract", retmode="text").text.strip()

    def pmcid(self, pmid):
        return parse_pmcid(self.get("elink.fcgi", dbfrom="pubmed", db="pmc", id=pmid, retmode="json").json())

    def fulltext(self, pmcid):
        r = self.get("efetch.fcgi", db="pmc", id=pmcid.removeprefix("PMC"), retmode="xml")
        return parse_fulltext(r.content)


def parse_pmcid(data):
    """Return the PMC ID of the article itself (not of articles that cite it)."""
    for linkset in data.get("linksets", []):
        for db in linkset.get("linksetdbs", []):
            if db.get("linkname") == "pubmed_pmc" and db.get("links"):
                return f"PMC{db['links'][0]}"
    return None


def parse_fulltext(xml):
    """Return the article body as plain text, or None if PMC does not share the body."""
    body = ET.fromstring(xml).find(".//body")
    if body is None:
        return None
    blocks = []
    for node in body.iter():
        if node.tag in ("title", "p"):
            text = re.sub(r"\s+", " ", "".join(node.itertext())).strip()
            if text:
                blocks.append(text)
    return "\n\n".join(blocks) or None


def read_pmids(path):
    """Read PMIDs from a text file, one per line; blank lines and # comments are ignored."""
    seen = {}
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        value = line.split("#")[0].strip()
        if value:
            if not value.isdigit():
                raise ValueError(f"Not a PubMed ID: {value!r}")
            seen[value] = None
    return list(seen)


def fetch(client, pmid, outdir):
    abstract = client.abstract(pmid)
    pmcid = client.pmcid(pmid)
    body = client.fulltext(pmcid) if pmcid else None
    status = "fulltext" if body else "abstract_only"
    parts = [f"PMID: {pmid}", f"PMCID: {pmcid or '-'}", f"Status: {status}", "", abstract]
    if body:
        parts += ["", "=" * 70, "", body]
    name = f"{pmid}_{status}.txt"
    (outdir / name).write_text("\n".join(parts) + "\n", encoding="utf-8")
    return {"pmid": pmid, "pmcid": pmcid or "", "status": status, "file": name}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pmids", help="text file with one PubMed ID per line")
    ap.add_argument("-o", "--out", default="output", help="output folder (default: output)")
    args = ap.parse_args(argv)

    pmids = read_pmids(args.pmids)
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    client = Client(os.environ.get("NCBI_API_KEY"))
    rows = []
    for i, pmid in enumerate(pmids, 1):
        try:
            row = fetch(client, pmid, outdir)
        except (requests.RequestException, ET.ParseError, ValueError) as e:
            row = {"pmid": pmid, "pmcid": "", "status": f"error: {type(e).__name__}", "file": ""}
        rows.append(row)
        print(f"[{i}/{len(pmids)}] {pmid}: {row['status']}")
    with open(outdir / "summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["pmid", "pmcid", "status", "file"])
        w.writeheader()
        w.writerows(rows)
    return 1 if any(r["status"].startswith("error") for r in rows) else 0


if __name__ == "__main__":
    sys.exit(main())
