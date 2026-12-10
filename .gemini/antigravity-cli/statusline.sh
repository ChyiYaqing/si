#!/bin/bash
# Agy CLI statusline:
# Line 1: Agent State | [Subagents/Tasks] | [Mode] | Model (Tokens) | Context %
# Line 2: All Model-Provider Quotas (Gemini / 3P / ...) 5h & 7d used % (reset)
exec 2>/dev/null

input=$(cat)
[ -z "$input" ] && exit 0

us=$(printf '\037')

jq_query='
  def bucket_pct($b):
    if $b == null then "null"
    elif ($b.disabled // false) then "off"
    elif $b.remaining_fraction != null then ((1 - $b.remaining_fraction) * 100 | round | tostring)
    else "null" end;
  def bucket_sec($b):
    if $b == null or ($b.disabled // false) then "0"
    else
      (($b.reset_in_seconds // 0) | floor) as $s |
      if $s > 0 and $s <= 31622400 then ($s | tostring) else "0" end
    end;
  def group_rank($g):
    if $g == "gemini" then "0_" + $g
    elif $g == "3p" then "1_" + $g
    else "2_" + $g end;

  (.model.display_name // .model.id // "-") as $model |
  ((.model.id // .model.display_name // "") | ascii_downcase) as $mid |
  (if ($mid | test("claude|gpt|openai|anthropic|sonnet|opus|haiku|codex|\\bo[134]\\b")) then "3p"
   elif ($mid | test("gemini|orchestrator|argon|neon|carbon|hydrogen")) then "gemini"
   else "" end) as $active_group |
  ((.context_window.total_input_tokens // 0) + (.context_window.total_output_tokens // 0) | tostring) as $tokens |
  (.context_window.used_percentage // 0 | round | tostring) as $ctx_pct |
  (.agent_state // "") as $agent_state |
  (if .tool_confirmation_pending == true then "1" else "0" end) as $confirm |
  (.agent.name // "") as $agent_name |
  (([.subagents[]? | select(.status == "running")] | length) | tostring) as $subagents |
  ((.task_count // 0) | floor | tostring) as $tasks |
  ((.pending_input_count // 0) | floor | tostring) as $pending |
  (.cycle_mode // "") as $cycle_mode |
  (.vim.mode // "") as $vim_mode |
  (.quota // {}) as $q |
  (
    [$q | keys[] |
      if endswith("-5h") then rtrimstr("-5h")
      elif endswith("-weekly") then rtrimstr("-weekly")
      else empty end
    ] | unique | sort_by(group_rank(.))
  ) as $groups |
  (
    [$model, $tokens, $ctx_pct, $active_group, $agent_state, $confirm, $agent_name, $subagents, $tasks, $pending, $cycle_mode, $vim_mode]
    | join("\u001f")
  ),
  (
    $groups[] as $g |
    ($q[$g + "-5h"] // null) as $b5 |
    ($q[$g + "-weekly"] // null) as $b7 |
    [$g, bucket_pct($b5), bucket_sec($b5), bucket_pct($b7), bucket_sec($b7)]
    | join("\u001f")
  )
'

parsed=$(printf '%s' "$input" | jq -r "$jq_query" 2>/dev/null)
[ -z "$parsed" ] && exit 0

# --- Colors ---
RESET="\033[0m"
BOLD="\033[1m"
DIM="\033[2m"
GREEN="\033[32m"
YELLOW="\033[33m"
RED="\033[31m"
BLUE="\033[94m"
MAGENTA="\033[95m"
CYAN="\033[96m"

format_seconds() {
    local diff="$1"
    [ -z "$diff" ] || [ "$diff" -le 0 ] 2>/dev/null && return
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

format_tokens() {
    local n="$1"
    [ -z "$n" ] && {
        printf "0"
        return
    }
    if [ "$n" -ge 1000 ] 2>/dev/null; then
        awk -v n="$n" 'BEGIN { printf "%.1fk", n/1000 }'
    else
        printf "%s" "$n"
    fi
}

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

group_label() {
    case "$1" in
        gemini) printf "Gemini" ;;
        3p)     printf "3P" ;;
        *)      printf "%s" "$1" ;;
    esac
}

format_bucket() {
    local label="$1" pct="$2" sec="$3"
    if [ "$pct" = "off" ]; then
        printf "%s%s: off%s" "$DIM" "$label" "$RESET"
    elif [ "$pct" != "null" ] && [ -n "$pct" ]; then
        local color reset_str
        color=$(usage_color "$pct")
        reset_str=$(format_seconds "$sec")
        printf "%s%s:%s %s%s%%%s%s" "$DIM" "$label" "$RESET" "$color" "$pct" "$RESET" "${reset_str:+ ${DIM}(${reset_str})${RESET}}"
    else
        printf "%s%s: --%s" "$DIM" "$label" "$RESET"
    fi
}

quota_line=""
first_line=1

while IFS= read -r row; do
    if [ "$first_line" -eq 1 ]; then
        first_line=0
        IFS="$us" read -r model_name used_tokens ctx_pct active_group agent_state tool_confirm agent_name subagents tasks pending_inputs cycle_mode vim_mode <<EOF
$row
EOF
        continue
    fi
    [ -z "$row" ] && continue
    IFS="$us" read -r g_key g_p5 g_r5 g_p7 g_r7 <<EOF
$row
EOF
    g_name=$(group_label "$g_key")
    if [ "$g_key" = "$active_group" ]; then
        g_prefix="${CYAN}${BOLD}▸ ${g_name}${RESET}"
    else
        g_prefix="${DIM}${g_name}${RESET}"
    fi
    b5_str=$(format_bucket "5h" "$g_p5" "$g_r5")
    b7_str=$(format_bucket "7d" "$g_p7" "$g_r7")
    g_segment="${g_prefix} ${b5_str} ${DIM}·${RESET} ${b7_str}"
    if [ -n "$quota_line" ]; then
        quota_line="${quota_line} ${DIM}|${RESET} ${g_segment}"
    else
        quota_line="$g_segment"
    fi
done <<EOF
$parsed
EOF

# --- Line 1: Agent State + Runtime + Model + Context ---
line1_parts=()

if [ -n "$agent_state" ] || [ "$tool_confirm" = "1" ]; then
    state_label="${agent_state//_/ }"
    if [ "$tool_confirm" = "1" ]; then
        state_text="${state_label:+${state_label} }(confirm)"
        state_part="${RED}${BOLD}● ${state_text}${RESET}"
    elif [ "$agent_state" = "error" ]; then
        state_part="${RED}${BOLD}● ${state_label}${RESET}"
    elif [ "$agent_state" = "idle" ]; then
        state_part="${GREEN}●${RESET} ${DIM}${state_label}${RESET}"
    else
        state_part="${YELLOW}● ${state_label}${RESET}"
    fi
    if [ -n "$agent_name" ]; then
        state_part="${state_part} ${DIM}[${agent_name}]${RESET}"
    fi
    line1_parts+=("$state_part")
fi

runtime_bits=()
if [ "${subagents:-0}" -gt 0 ] 2>/dev/null; then
    runtime_bits+=("${CYAN}sub:${subagents}${RESET}")
fi
if [ "${tasks:-0}" -gt 0 ] 2>/dev/null; then
    runtime_bits+=("${YELLOW}task:${tasks}${RESET}")
fi
if [ "${pending_inputs:-0}" -gt 0 ] 2>/dev/null; then
    runtime_bits+=("${MAGENTA}q:${pending_inputs}${RESET}")
fi
if [ "${#runtime_bits[@]}" -gt 0 ]; then
    rt_str="${runtime_bits[0]}"
    for ((i = 1; i < ${#runtime_bits[@]}; i++)); do
        rt_str="${rt_str} ${runtime_bits[$i]}"
    done
    line1_parts+=("$rt_str")
fi

mode_bits=()
if [ -n "$cycle_mode" ] && [ "$cycle_mode" != "default" ] && [ "$cycle_mode" != "auto" ]; then
    mode_bits+=("${MAGENTA}${cycle_mode}${RESET}")
fi
if [ -n "$vim_mode" ]; then
    mode_bits+=("${DIM}${vim_mode}${RESET}")
fi
if [ "${#mode_bits[@]}" -gt 0 ]; then
    m_str="${mode_bits[0]}"
    for ((i = 1; i < ${#mode_bits[@]}; i++)); do
        m_str="${m_str} ${mode_bits[$i]}"
    done
    line1_parts+=("$m_str")
fi

if [ -n "$model_name" ] && [ "$model_name" != "-" ]; then
    tokens_str=$(format_tokens "${used_tokens:-0}")
    line1_parts+=("${CYAN}${model_name}${RESET} ${DIM}(${tokens_str})${RESET}")
fi

if [ "${ctx_pct:-0}" -ge 85 ] 2>/dev/null; then
    ctx_color="$RED"
elif [ "${ctx_pct:-0}" -ge 70 ] 2>/dev/null; then
    ctx_color="$YELLOW"
else
    ctx_color="$GREEN"
fi
line1_parts+=("${DIM}Context${RESET} ${ctx_color}${ctx_pct}%${RESET}")

line1=""
for part in "${line1_parts[@]}"; do
    if [ -n "$line1" ]; then
        line1="${line1} ${DIM}|${RESET} ${part}"
    else
        line1="$part"
    fi
done

if [ -z "$quota_line" ]; then
    quota_line="${DIM}5h: -- · 7d: --${RESET}"
fi

printf "%b\n%b\n" "$line1" "$quota_line"
