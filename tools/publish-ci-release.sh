#!/usr/bin/env bash
set -euo pipefail
input=$1
repo=$GITHUB_REPOSITORY
sha=$RELEASE_SHA
version=$RELEASE_VERSION
tag=v$version

tag_sha=$(git ls-remote origin "refs/tags/$tag" "refs/tags/$tag^{}" | tail -n 1 | cut -f1)
if [[ -n "$tag_sha" && "$tag_sha" != "$sha" ]]; then
    printf 'Tag %s already points at %s, expected %s\n' "$tag" "$tag_sha" "$sha" >&2
    exit 1
fi

release=$(gh api --paginate "repos/$repo/releases?per_page=100" --jq ".[] | select(.tag_name == \"$tag\") | [.id, .draft] | @tsv")
if [[ -n "$release" ]]; then
    read -r release_id draft <<< "$release"
    if [[ "$draft" == false ]]; then
        existing=$(gh api "repos/$repo/commits/$tag" --jq .sha)
        [[ "$existing" == "$sha" ]]
        printf 'Release %s already published for %s\n' "$tag" "$sha"
        exit 0
    fi
    expected=$(gh api "repos/$repo/releases/$release_id" --jq .target_commitish)
    [[ "$expected" == "$sha" ]]
else
    notes="$RUNNER_TEMP/release-notes-$sha.md"
    cat > "$notes" <<NOTES
Builds do commit [${sha:0:7}](https://github.com/$repo/commit/$sha). [CI](https://github.com/$repo/actions/runs/$GITHUB_RUN_ID).

Linux ARM64 e macOS ARM64 incluem hosts de desenvolvimento.
NOTES
    release_id=$(gh api --method POST "repos/$repo/releases" \
        -f tag_name="$tag" -f target_commitish="$sha" -f name="Alex Kidd Recomp $tag" \
        -F body="@$notes" -F draft=true --jq .id)
fi
test -n "$release_id"

# The tag lookup can lag behind the draft creation response.
for attempt in 1 2 3 4 5 6; do
    visible_id=$(gh release view "$tag" --repo "$repo" --json databaseId --jq .databaseId 2>/dev/null || true)
    if [[ "$visible_id" == "$release_id" ]]; then
        break
    fi
    sleep "$attempt"
done
if [[ "$visible_id" != "$release_id" ]]; then
    printf 'Draft %s (%s) is not yet visible by tag\n' "$tag" "$release_id" >&2
    exit 1
fi

mkdir -p release-assets
name=AlexKiddRecomp-v$version
cp "$input/android-arm64-$sha/$name-android-arm64.apk" release-assets/
cp "$input/linux-x86-64-qemu-$sha/$name-Linux-x86_64.AppImage" release-assets/
cp "$input/linux-x86-64-qemu-$sha/$name-Linux-x86_64.tar.xz" release-assets/
cp "$input/linux-arm64-headless-$sha/alex-kidd-linux-arm64-headless.tar.gz" "release-assets/$name-Linux-arm64-headless-debug.tar.gz"
cp "$input/linux-arm64-desktop-$sha/alex-kidd-linux-arm64-desktop.tar.gz" "release-assets/$name-Linux-arm64-desktop-debug.tar.gz"
cp "$input/macos-arm64-host-$sha/AlexKiddRecomp-macos-arm64-host.tar.gz" "release-assets/$name-macOS-arm64-host-debug.tar.gz"
tar -xOf "release-assets/$name-Linux-x86_64.tar.xz" ./recomplauncher.json > release-assets/recomplauncher.json

cd release-assets
sha256sum -- * > SHA256SUMS
gh release upload "$tag" --repo "$repo" --clobber -- *
diff -u <(sha256sum -- * | sort) \
    <(gh api "repos/$repo/releases/$release_id/assets" \
        --jq '.[] | select(.state == "uploaded") | "\(.digest | ltrimstr("sha256:"))  \(.name)"' | sort)
gh api --method PATCH "repos/$repo/releases/$release_id" \
    -F draft=false -F prerelease=false -f make_latest=legacy --jq .html_url
