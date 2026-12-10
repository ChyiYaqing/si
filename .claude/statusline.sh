#!/bin/bash
# Claude Code statusline: Context % | 5h: % (reset) | 7d: % (reset)
exec 2>/dev/null

CACHE_DIR="$HOME/.cache/statusline"
CACHE_FILE="$CACHE_DIR/last.json"
CACHE_MAX_AGE=21600 # 6 hours: one full rate_limit window

input=$(cat) # claude code passes the JSON state data of the current session to the script via stdin

tab=$(printf '\t')

# Full parse: context + rate_limits
# @tsv: is a built-in output formatter in jq.
# Its function is convert jq array into TSV (Tab-Separated Values) format for output
jq_full='[
  (.model.display_name // "-"),
  ((.context_window.current_usage.input_tokens // 0)
   + (.context_window.current_usage.cache_creation_input_tokens // 0)
   + (.context_window.current_usage.cache_read_input_tokens // 0) | tostring),
  (.context_window.context_window_size // 0 | tostring),
  (.rate_limits.five_hour.used_percentage // null | if . then (. | round | tostring) else "null" end),
  (.rate_limits.five_hour.resets_at // "" | tostring),
  (.rate_limits.seven_day.used_percentage // null | if . then (. | round | tostring) else "null" end),
  (.rate_limits.seven_day.resets_at // "" | tostring)
] | @tsv'

# Partial parse: rate_limits (used for cache retrieval)
jq_rl='[
  (.rate_limits.five_hour.used_percentage // null | if . then (. | round | tostring) else "null" end),
  (.rate_limits.five_hour.resets_at // "" | tostring),
  (.rate_limits.seven_day.used_percentage // null | if . then (. | round | tostring) else "null" end),
  (.rate_limits.seven_day.resets_at // "" | tostring)
] | @tsv'

cache_file_mtime() {
    local path="$1"
    local ts=""
    ts=$(stat -c %Y "$path" 2>/dev/null || true)
    if [ -z "$ts" ]; then
        ts=$(stat -f %m "$path" 2>/dev/null || true)
    fi
    printf '%s\n' "${ts:-0}"
}

# Single jq pass for live input
parsed=""
[ -n "$input" ] && parsed=$(printf '%s' "$input" | jq -r "$jq_full" 2>/dev/null)

IFS="$tab" read -r model_name used_tokens window_size live_five_pct live_five_reset live_seven_pct live_seven_reset <<EOF
$parsed
EOF

five_pct="${live_five_pct:-}"
five_reset="${live_five_reset:-}"
seven_pct="${live_seven_pct:-}"
seven_reset="${live_seven_reset:-}"

# If rate_limits missing from live input, read from cache
if [ "$five_pct" = "null" ] || [ -z "$five_pct" ]; then
    if [ -f "$CACHE_FILE" ]; then
        cache_mtime=$(cache_file_mtime "$CACHE_FILE")
        cache_age=$(($(date +%s) - cache_mtime))
        if [ "$cache_age" -lt "$CACHE_MAX_AGE" ]; then
            cached=$(jq -r "$jq_rl" "$CACHE_FILE" 2>/dev/null)
            IFS="$tab" read -r five_pct five_reset seven_pct seven_reset <<EOF
$cached
EOF
        fi
    fi
fi

# Persist live rate_limits only when present (atomic write)
if [ "${live_five_pct:-}" != "null" ] && [ -n "${live_five_pct:-}" ] && [ -n "$input" ]; then
    mkdir -p "$CACHE_DIR"
    printf '%s' "$input" | jq '{rate_limits: .rate_limits}' \
        >"${CACHE_FILE}.tmp" 2>/dev/null &&
        mv "${CACHE_FILE}.tmp" "$CACHE_FILE" 2>/dev/null ||
        true
fi

# --- Colors ---
RESET="\033[0m"
DIM="\033[2m"
GREEN="\033[32m"
YELLOW="\033[33m"
RED="\033[31m"
BLUE="\033[94m"
MAGENTA="\033[95m"

# Format seconds remaining as "4h23m" or "1d21h"
format_reset() {
    local ts="$1"
    [ -z "$ts" ] && return
    local epoch now diff
    epoch=$(printf '%s' "$ts" | tr -dc '0-9')
    [ -z "$epoch" ] && return
    now=$(date +%s)
    diff=$((epoch - now))
    [ "$diff" -le 0 ] && return
    local mins=$((diff / 60))
    local hours=$((mins / 60))
    local days=$((hours / 24))
    if [ "$days" -ge 1 ]; then
        printf "%dd%dh" "$days" $((hours % 24))
    elif [ "$hours" -ge 1 ]; then
        printf "%dh%dm" "$hours" $((mins % 60))
    else
        printf "%dm" "$mins"
    fi
}

# Format token count as "1.2k" or "830"
format_tokens() {
    local n="$1"
    [ -z "$n" ] && { printf "0"; return; }
    if [ "$n" -ge 1000 ] 2>/dev/null; then
        awk -v n="$n" 'BEGIN { printf "%.1fk", n/1000 }'
    else
        printf "%s" "$n"
    fi
}

# Model
CYAN="\033[96m"
model_part=""
if [ -n "$model_name" ] && [ "$model_name" != "-" ]; then
    tokens_str=$(format_tokens "${used_tokens:-0}")
    model_part="${CYAN}${model_name}${RESET} ${DIM}(${tokens_str})${RESET} | "
fi

# Context %
ctx_pct=0
if [ "$window_size" -gt 0 ] 2>/dev/null; then
    ctx_pct=$(awk -v u="${used_tokens:-0}" -v t="$window_size" 'BEGIN { printf "%d", (u/t)*100 }')
fi
if [ "$ctx_pct" -ge 85 ] 2>/dev/null; then
    ctx_color="$RED"
elif [ "$ctx_pct" -ge 70 ] 2>/dev/null; then
    ctx_color="$YELLOW"
else
    ctx_color="$GREEN"
fi
context_part="${DIM}Context${RESET} ${ctx_color}${ctx_pct}%${RESET}"

# Usage color
usage_color() {
    local pct="$1"
    if [ "$pct" -ge 90 ] 2>/dev/null; then
        printf "%s" "$RED"
    elif [ "$pct" -ge 70 ] 2>/dev/null; then
        printf "%s" "$MAGENTA"
    else
        printf "%s" "$BLUE"
    fi
}

# 5h part
if [ "$five_pct" != "null" ] && [ -n "$five_pct" ]; then
    color=$(usage_color "$five_pct")
    reset_str=$(format_reset "$five_reset")
    if [ -n "$reset_str" ]; then
        five_part="${DIM}5h:${RESET} ${color}${five_pct}%${RESET} ${DIM}(${reset_str})${RESET}"
    else
        five_part="${DIM}5h:${RESET} ${color}${five_pct}%${RESET}"
    fi
else
    five_part="${DIM}5h: --${RESET}"
fi

# 7d part
if [ "$seven_pct" != "null" ] && [ -n "$seven_pct" ]; then
    color=$(usage_color "$seven_pct")
    reset_str=$(format_reset "$seven_reset")
    if [ -n "$reset_str" ]; then
        seven_part="${DIM}7d:${RESET} ${color}${seven_pct}%${RESET} ${DIM}(${reset_str})${RESET}"
    else
        seven_part="${DIM}7d:${RESET} ${color}${seven_pct}%${RESET}"
    fi
else
    seven_part="${DIM}7d: --${RESET}"
fi

printf "%b%b | %b | %b\n" "$model_part" "$context_part" "$five_part" "$seven_part"
