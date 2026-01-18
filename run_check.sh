#!/bin/bash
# Broadway Ticket Monitor - Accurate Complete Scraping

cd "$(dirname "$0")"
source venv/bin/activate
python accurate_monitor.py "$@"
