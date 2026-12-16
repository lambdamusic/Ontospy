#!/bin/bash

# Tag a release on master and push the tag, after the release PR is merged and
# before tools/run-make-release.sh.
#
#   tools/run-tag-release.sh 2.8
#
# Tags the tip of master as vX.Y (a plain tag, like the earlier ones), after checking
# that master is clean and level with origin, that ontospy/VERSION.py says X.Y, and
# that the tag doesn't exist yet. Asks before pushing.

VERSION="${1#v}"   # accepts 2.8 or v2.8
TAG="v$VERSION"

if [ -z "$1" ]; then
    echo "Usage: $0 <version>   (eg $0 2.8)"
    exit 1
fi
if ! [[ "$VERSION" =~ ^[0-9]+(\.[0-9]+)+$ ]]; then
    echo "ERROR: '$1' doesn't look like a version (eg 2.8)"
    exit 1
fi

cd "$(git rev-parse --show-toplevel)" || exit 1

if [ "$(git branch --show-current)" != "master" ]; then
    echo "ERROR: not on master (on $(git branch --show-current)): git switch master"
    exit 1
fi
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
    echo "ERROR: master has uncommitted changes:"
    git status --short --untracked-files=no
    exit 1
fi

git fetch -q origin master --tags || exit 1
if [ "$(git rev-parse HEAD)" != "$(git rev-parse origin/master)" ]; then
    echo "ERROR: master isn't level with origin/master: git pull"
    exit 1
fi

FILE_VERSION=$(sed -n 's/^__version__ = "\(.*\)".*/\1/p' ontospy/VERSION.py)
if [ "$FILE_VERSION" != "$VERSION" ]; then
    echo "ERROR: ontospy/VERSION.py says $FILE_VERSION, not $VERSION"
    exit 1
fi

if git rev-parse -q --verify "refs/tags/$TAG" >/dev/null; then
    echo "ERROR: tag $TAG already exists, on $(git log --oneline -1 "$TAG")"
    exit 1
fi

echo "Tagging $TAG on: $(git log --oneline -1 HEAD)"
read -r -p "Create and push $TAG to origin? [y/N] " answer
if [ "$answer" != "y" ] && [ "$answer" != "Y" ]; then
    echo "Nothing done."
    exit 1
fi

git tag "$TAG" || exit 1
git push origin "$TAG" || exit 1
echo "Done: $TAG pushed. Next: tools/run-make-release.sh"
