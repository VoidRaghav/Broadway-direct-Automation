#!/bin/bash
# Broadway Ticket Scraper - Complete Data Extraction

cd "$(dirname "$0")"
source venv/bin/activate
python broadway_scraper.py "$@"
