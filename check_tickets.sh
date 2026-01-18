#!/bin/bash
# Broadway Ticket Monitor - Enhanced with Date/Time Support

cd "$(dirname "$0")"
source venv/bin/activate
python ticket_monitor.py "$@"
