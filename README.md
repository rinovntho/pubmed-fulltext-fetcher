# pubmed-fulltext-fetcher

Command-line tool that takes a list of PubMed IDs and saves each abstract, plus the open-access full text when PubMed Central shares it. I built it for the screening and data-extraction stage of literature reviews.

## Use

```
pip install -r requirements.txt
python pubmed_fetch.py example_pmids.txt -o output
```

The input is a text file with one PubMed ID per line. Lines can carry `#` comments.

Each article is saved as `<pmid>_fulltext.txt` or `<pmid>_abstract_only.txt`, and `summary.csv` lists the result for every ID.

Set the `NCBI_API_KEY` environment variable if you have an [NCBI API key](https://www.ncbi.nlm.nih.gov/account/settings/) and want faster downloads.

## Good to know

- It uses the official NCBI E-utilities API and stays within its rate limits.
- An article is matched only to its own PubMed Central record. PubMed also returns links to articles that *cite* it, and mixing the two gives you the wrong paper.
- Full text means headings and paragraphs from the article body. Tables and figures are not extracted reliably, so check numbers against the original.
- Articles that are not shared in PubMed Central are saved as abstracts only.

## Tests

```
pip install pytest
pytest
```

## License

GPL-3.0
