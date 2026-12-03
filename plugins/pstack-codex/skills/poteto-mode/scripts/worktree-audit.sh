#!/usr/bin/env bash
# Read-only worktree prune audit. Classifies every linked Git worktree by size,
# merge state, local edits, and available remote/PR state. Session use requires
# a separate scoped check. It emits advice and never deletes a worktree.
#
# Usage: worktree-audit.sh [-b|--base <ref>] [repo-path]
#   repo-path defaults to the current repo.
#   -b sets the ref the MERGED column checks against (e.g. origin/integration).
#   Without it the base is origin/HEAD, then origin/main, then origin/master.
#   The audit uses existing refs. Fetch separately if the refs need refreshing.
set -euo pipefail

base=""
while [ $# -gt 0 ]; do
	case "$1" in
	-b|--base) [ $# -ge 2 ] || { echo "error: $1 needs a ref" >&2; exit 2; }; base="$2"; shift 2 ;;
	-h|--help) sed -n '2,/^set -euo pipefail/p' "$0" | sed '$d; s/^# \{0,1\}//'; exit 0 ;;
	-*) echo "error: unknown option: $1" >&2; exit 2 ;;
	*) break ;;
	esac
done
[[ $# -le 1 ]] || { echo "error: expected at most one repository path" >&2; exit 2; }

repo="${1:-}"
if [[ -z "$repo" ]] && ! repo=$(git rev-parse --show-toplevel 2>/dev/null); then
	echo "not in a git repo; pass a repo path" >&2
	exit 1
fi
cd "$repo" || exit 1
git rev-parse --git-dir >/dev/null 2>&1 || { echo "error: not a git repo: $repo" >&2; exit 1; }

worktree_records=$(mktemp)
trap 'rm -f -- "$worktree_records"' EXIT
git worktree list --porcelain -z > "$worktree_records"

if [ -z "$base" ]; then
	for cand in "$(git symbolic-ref --quiet refs/remotes/origin/HEAD 2>/dev/null)" refs/remotes/origin/main refs/remotes/origin/master; do
		[ -n "$cand" ] && git rev-parse --verify --quiet "$cand^{commit}" >/dev/null && { base="$cand"; break; }
	done
	[ -z "$base" ] && { echo "error: no base ref (origin/HEAD, origin/main, origin/master all missing); pass -b <ref>" >&2; exit 1; }
	echo "warn: no -b given; MERGED checks against $base" >&2
fi

base_head=$(git rev-parse --verify --quiet --end-of-options "$base^{commit}" 2>/dev/null) || { echo "error: base ref not found: $base" >&2; exit 1; }

# PR state by branch, fetched once as [{number, state, head}] with a lowercase
# state. Origin when its CLI can read this repo's PRs, otherwise gh. Empty when
# neither can.
prs=""
if command -v jq >/dev/null 2>&1 && command -v origin >/dev/null 2>&1 \
	&& raw=$(origin pr list --author "@me" --state all --limit 1000 \
		--json number,status,headRef 2>/dev/null); then
	prs=$(printf '%s' "$raw" | jq '[.[] | {number, state: (.status | ascii_downcase), head: .headRef}]' 2>/dev/null) || prs=""
elif command -v jq >/dev/null 2>&1 && raw=$(gh pr list --author "@me" --state all --limit 1000 \
	--json number,state,headRefName 2>/dev/null); then
	prs=$(printf '%s' "$raw" | jq '[.[] | {number, state: (.state | ascii_downcase), head: .headRefName}]' 2>/dev/null) || prs=""
fi
now=$(date +%s)

echo "# base: $base"
printf "SIZE\tAGE\tMERGED\tDIRTY\tREMOTE\tPR\tSESSION_USE\tBUCKET\tWORKTREE\n"

first=yes
while IFS= read -r -d '' record; do
	[[ "$record" == "worktree "* ]] || continue
	if [[ "$first" == yes ]]; then
		first=no
		continue
	fi
	wt=${record#worktree }
	if [[ ! -d "$wt" ]]; then
		printf "?\t?\t?\t?\t?\t?\tunknown\treview\t%q\n" "$wt"
		continue
	fi

	size=$(du -sh "$wt" 2>/dev/null | awk '{print $1}') || size="?"
	age="?"; merged="?"
	if head=$(git -C "$wt" rev-parse --verify --quiet 'HEAD^{commit}'); then
		if head_ts=$(git -C "$wt" show -s --format='%ct' "$head" 2>/dev/null); then
			age="$(( (now - head_ts) / 86400 ))d"
		fi
		if git merge-base --is-ancestor "$head" "$base_head" 2>/dev/null; then
			merged=YES
		elif [[ $? == 1 ]]; then
			merged=no
		fi
	else
		head=""
	fi

	# Distinguish real WIP (tracked edits) from disposable untracked scratch.
	if ! porcelain=$(git --no-optional-locks -C "$wt" status --porcelain); then dirty="?"
	elif [[ -z "$porcelain" ]]; then
		if [[ "$size" == "?" ]]; then dirty="?"; else dirty=clean; fi
	elif printf '%s\n' "$porcelain" | grep -qv '^??'; then
		dirty="wip:$(printf '%s\n' "$porcelain" | grep -cv '^??')"
	else dirty="scratch:$(printf '%s\n' "$porcelain" | grep -c '^??')"; fi

	branch=$(git -C "$wt" symbolic-ref --quiet HEAD 2>/dev/null || echo "")
	branch=${branch#refs/heads/}
	remote_ref="refs/remotes/origin/$branch"
	if [[ -z "$head" ]]; then remote="?"
	elif [[ -z "$branch" ]]; then remote=detached
	elif ! git show-ref --verify --quiet "$remote_ref"; then remote=no-remote
	elif counts=$(git rev-list --left-right --count "$remote_ref...$head" 2>/dev/null); then
		read -r behind ahead <<<"$counts"
		case "$behind:$ahead" in
			0:0) remote=pushed ;;
			0:*) remote="ahead$ahead" ;;
			*:0) remote="behind$behind" ;;
			*) remote="ahead$ahead/behind$behind" ;;
		esac
	else remote="?"; fi

	pr="?"
	if [[ -n "$branch" && -n "$prs" ]]; then
		pr=$(jq -r --arg b "$branch" \
			'[.[] | select(.head==$b)] | sort_by(if .state=="open" or .state=="draft" then 0 else 1 end) | first | if .==null then "-" else "#\(.number)/\(.state)" end' <<<"$prs")
	fi

	if [[ "$dirty" != clean ]]; then bucket=hold-changes
	elif [[ "$pr" == */open || "$pr" == */draft ]]; then bucket=hold-open-pr
	elif [[ "$merged" == YES ]]; then bucket=verify-session-use
	else bucket=review; fi

	printf "%s\t%s\t%s\t%s\t%s\t%s\tunknown\t%s\t%q\n" \
		"$size" "$age" "$merged" "$dirty" "$remote" "$pr" "$bucket" "$wt"
done < "$worktree_records" | sort -t$'\t' -k1,1 -rh
