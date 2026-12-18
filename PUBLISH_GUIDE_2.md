# Publishing guide

*Use this only after the checklist is finished. Total time: about 40 minutes.*

## Text to copy

**Archive title:** Federal IT Investment Outcomes Archive: Federal IT Dashboard public data, snapshot of 17 December 2026

**Archive description:** A complete copy of the 12 public IT Portfolio data feeds of the Federal IT Dashboard (CSV and JSON), with public business case pages, two earlier official copies from GSA, official documentation and matched USAspending records. Every downloaded file has a logged source, time and SHA-256 fingerprint. Saved because the Office of Management and Budget announced in April 2026 that the Dashboard will be closed. Not an official government product.

**Keywords:** federal IT; IT Dashboard; FITARA; CIO risk rating; open government data; cost overrun

**Creator:** Ayolka, Flavia Abane. Affiliation: Independent Researcher. ORCID: 0009-0002-0001-7550

## Part A: Put the Archive on Zenodo (15 min)

1. Go to https://zenodo.org/login and choose "Sign in with ORCID".
2. Open https://zenodo.org/uploads/new.
3. Drag `federal-it-archive-2026-12-17.zip` into the file box. Wait for the upload to reach 100%.
4. Under "Do you already have a DOI?", choose "No".
5. Resource type: **Dataset**. Paste the title. Set the publication date to today.
6. Add yourself as creator. Paste the description and keywords.
7. License: **Creative Commons Attribution 4.0**. In the description, keep the sentence that the source records are US government works.
8. Press "Preview" and read the page. Then press "Publish". A published file cannot be removed, so check first.
9. Copy the DOI from the right side of the page. It starts with `10.5281/zenodo.`

## Part B: Put the project on GitHub (10 min)

1. Sign in as Flavia-Abane-Ayolka. Open https://github.com/new.
2. Repository name: `federal-it-outcomes`. Choose "Public". Leave the other boxes empty. Press "Create repository".
3. Unzip `federal-it-benchmark-v0.1.zip` on your computer. On GitHub, press "uploading an existing file". Drag in everything **inside** the folder. Press "Commit changes".

Or connect GitHub to Claude at https://claude.ai/customize/connectors and ask Claude to do Part B.

## Part C: Benchmark DOI

The plan calls for version 1.0 in May 2027. When it is ready, repeat Part A with the benchmark zip. In "Related works", add the Archive DOI with the relation "Is derived from".
