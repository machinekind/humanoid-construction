#!/bin/sh
# Check out the two revisions that a pull request compares, side by side.
#
#   revisions.sh <base-ref> <head-ref> <dir>
#
# <dir>/base holds the commit the head branched from, so changes that reached
# the base branch later stay out of the comparison. <dir>/head holds the head.
# For a merged pull request pass the parents of its merge commit:
#   revisions.sh <merge>^1 <merge>^2 <dir>
# Keep <dir> outside the repository. Remove both with `git worktree remove`.
set -eu

if [ $# -ne 3 ]; then
    sed -n '2,10s/^# \{0,1\}//p' "$0" >&2
    exit 2
fi

fork=$(git merge-base "$1" "$2")
head=$(git rev-parse --verify "$2^{commit}")
mkdir -p "$3"
git worktree add --quiet --detach "$3/base" "$fork"
git worktree add --quiet --detach "$3/head" "$head"

echo "base $(git rev-parse --short "$fork")  $3/base"
echo "head $(git rev-parse --short "$head")  $3/head"
git diff --stat "$fork" "$head" | tail -n 1
