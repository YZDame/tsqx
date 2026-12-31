#!/bin/bash
# Run from a committed candidate. No remote writes.
set -euo pipefail
dest=${1:?provide a new backup directory}
mkdir "$dest"
dest=$(realpath "$dest")
head=$(git rev-parse HEAD)
repo=YZDame/tsqx-book
git clone --mirror "https://github.com/$repo.git" "$dest/source.git"
git -C "$dest/source.git" show-ref > "$dest/refs"
git -C "$dest/source.git" bundle create "$dest/history.bundle" --all
git bundle verify "$dest/history.bundle"
gh api "repos/$repo" > "$dest/repo.json"
for path in issues issues/comments pulls/comments releases tags branches; do
  gh api --paginate "repos/$repo/$path?state=all&per_page=100" | jq -s "add" > "$dest/${path//\//-}.json"
done
gh api "repos/$repo/pulls/9/reviews" > "$dest/reviews.json"
test "$(git -C "$dest/source.git" rev-parse refs/heads/main)" = 702e3be451848b75dc6296a033b3b30f1409864b
test "$(git -C "$dest/source.git" rev-parse refs/heads/feat/upstream-v2-book-layout)" = da93fedf87e4b37ee062d1ee87c10f497145771c
git clone --bare "$dest/history.bundle" "$dest/book.git"
git -C "$dest/book.git" branch archive/original-main refs/heads/main
git -C "$dest/book.git" fetch "$(pwd)" "$head:refs/heads/reader-candidate"
git -C "$dest/book.git" symbolic-ref HEAD refs/heads/reader-candidate
git -C "$dest/book.git" fsck --full
git -C "$dest/book.git" bundle create "$dest/candidate.bundle" --all
(cd "$dest"; sha256sum *.bundle *.json refs > SHA256SUMS; sha256sum -c SHA256SUMS)
