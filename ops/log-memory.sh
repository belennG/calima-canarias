#!/usr/bin/env bash
# Appends one line of memory and swap figures to a log, called by cron every 10
# minutes (see ops/crontab). After a week or two, the log answers whether 1 GB of RAM
# plus 1 GB of swap is enough, or the droplet needs resizing.
#
# How to read it:
# - swap_used_mb going up and staying flat is fine: idle memory parked on disk.
# - pages_swapped_in / pages_swapped_out are the kernel's running totals since boot.
#   If they climb every hour, the machine keeps moving memory to and from disk because
#   it is short of RAM, and everything slows down. That is the signal to resize.
# See docs/incidents/2026-12-03-api-out-of-memory.md for the background.

set -euo pipefail

# The default is the droplet's; the environment overrides it in ops/tests/.
LOG_FILE=${LOG_FILE:-/root/memory.log}

meminfo_mb() {
  awk -v field="$1:" '$1 == field { print int($2 / 1024) }' /proc/meminfo
}

vmstat_counter() {
  awk -v field="$1" '$1 == field { print $2 }' /proc/vmstat
}

available_mb=$(meminfo_mb MemAvailable)
swap_used_mb=$(( $(meminfo_mb SwapTotal) - $(meminfo_mb SwapFree) ))

echo "$(date -u '+%Y-%m-%dT%H:%M:%SZ')" \
  "available_mb=$available_mb" \
  "swap_used_mb=$swap_used_mb" \
  "pages_swapped_in=$(vmstat_counter pswpin)" \
  "pages_swapped_out=$(vmstat_counter pswpout)" \
  >> "$LOG_FILE"
