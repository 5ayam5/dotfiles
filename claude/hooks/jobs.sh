#!/bin/bash
# SessionStart: give each NEW background job a scratch dir on the 12 TB drive
[ -n "$CLAUDE_JOB_DIR" ] || exit 0 # background jobs only
t="$CLAUDE_JOB_DIR/tmp"
[ -d "$t" ] && [ ! -L "$t" ] && [ -z "$(ls -A "$t")" ] || exit 0 # fresh, empty tmp only
dest="$HOME/work/claude-job-tmp/$(basename "$CLAUDE_JOB_DIR")" # ~/work is on the big drive
mkdir -p "$dest" && rmdir "$t" && ln -s "$dest" "$t"
exit 0
