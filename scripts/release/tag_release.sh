#!/usr/bin/env bash
# Tags a release commit and pushes the tag, which triggers .github/workflows/release.yml.
# Usage: scripts/release/tag_release.sh v1.0.0
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."

VERSION="${1:?Usage: scripts/release/tag_release.sh vX.Y.Z}"

if [[ ! "$VERSION" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  echo "Version must look like vX.Y.Z (got: $VERSION)" >&2
  exit 1
fi

if [ -n "$(git status --porcelain)" ]; then
  echo "Working tree is not clean. Commit or stash changes first." >&2
  exit 1
fi

CURRENT_BRANCH="$(git rev-parse --abbrev-ref HEAD)"
if [ "$CURRENT_BRANCH" != "main" ]; then
  echo "Refusing to tag from '$CURRENT_BRANCH'. Check out main first." >&2
  exit 1
fi

git fetch origin main --quiet
if [ "$(git rev-parse HEAD)" != "$(git rev-parse origin/main)" ]; then
  echo "Local main is not up to date with origin/main. Pull first." >&2
  exit 1
fi

echo "${VERSION#v}" > VERSION
git add VERSION
git commit -m "Release ${VERSION}"
git tag -a "$VERSION" -m "JAHAZI ${VERSION}"

echo "Tag ${VERSION} created locally. Push it with:"
echo "  git push origin main --follow-tags"
