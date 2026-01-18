#!/bin/bash
# Broadway Ticket Checker - Easy Run Script

cd "$(dirname "$0")"
source venv/bin/activate
python broadway_monitor.py "$@"
