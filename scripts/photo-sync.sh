#!/bin/bash
# Optional macOS helper: sync a folder of pictures to the Pi every 10 min (run from launchd).
# Settings (environment variables, all optional):
#   HOMEPOD_PHOTOS_SRC  folder to mirror              default: ~/Pictures/Home Pod Photos
#   HOMEPOD_PI_HOST     ssh host alias of the Pi      default: homepod
#   HOMEPOD_PI_DIR      photos folder on the Pi       default: home-pod-ai/src/photos  (= <data_dir>/photos)
# HEIC/HEIF files are converted to JPEG with sips. Deletions on the Mac are mirrored (--delete).
set -u
export PATH="/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin"
SRC="${HOMEPOD_PHOTOS_SRC:-$HOME/Pictures/Home Pod Photos}"
PI_HOST="${HOMEPOD_PI_HOST:-homepod}"
PI_DIR="${HOMEPOD_PI_DIR:-home-pod-ai/src/photos}"
STAGE="$HOME/Library/Application Support/HomePodPhotoSync/stage"
LOG="$HOME/Library/Logs/homepod-photo-sync.log"
mkdir -p "$STAGE" "$(dirname "$LOG")"
[ -d "$SRC" ] || { echo "$(date '+%F %T') source folder missing, skipping" >> "$LOG"; exit 0; }

LOCK="$STAGE.lock"
if ! mkdir "$LOCK" 2>/dev/null; then
  if [ -n "$(find "$LOCK" -maxdepth 0 -mmin +30 2>/dev/null)" ]; then rmdir "$LOCK"; mkdir "$LOCK" || exit 0; else exit 0; fi
fi
trap 'rmdir "$LOCK" 2>/dev/null' EXIT

want=""
while IFS= read -r -d '' f; do
  rel="${f#$SRC/}"
  base="$(basename "$rel")"
  case "$base" in .*) continue;; esac
  ext="$(echo "${base##*.}" | tr 'A-Z' 'a-z')"
  dir="$(dirname "$rel")"
  stem="${base%.*}"
  case "$ext" in
    heic|heif)
      out="$dir/$stem.jpg"; [ "$dir" = "." ] && out="$stem.jpg"
      dst="$STAGE/$out"
      if [ ! -f "$dst" ] || [ "$f" -nt "$dst" ]; then
        mkdir -p "$(dirname "$dst")"
        if sips -s format jpeg -s formatOptions 90 --out "$dst.tmp.jpg" "$f" >/dev/null 2>&1; then
          mv -f "$dst.tmp.jpg" "$dst"
        else
          echo "$(date '+%F %T') HEIC convert failed: $rel" >> "$LOG"; rm -f "$dst.tmp.jpg"; continue
        fi
      fi
      ;;
    jpg|jpeg|png|webp|bmp|gif)
      out="$rel"; dst="$STAGE/$out"
      if [ ! -f "$dst" ] || [ "$f" -nt "$dst" ] || [ "$(stat -f %z "$f")" != "$(stat -f %z "$dst")" ]; then
        mkdir -p "$(dirname "$dst")"; cp -p "$f" "$dst"
      fi
      ;;
    *) continue;;
  esac
  want="$want$out
"
done < <(find "$SRC" -type f -print0)

while IFS= read -r -d '' s; do
  rel="${s#$STAGE/}"
  if ! printf '%s' "$want" | grep -Fxq -- "$rel"; then rm -f "$s"; fi
done < <(find "$STAGE" -type f -print0)
find "$STAGE" -mindepth 1 -type d -empty -delete 2>/dev/null

if ! ssh -o ConnectTimeout=8 -o BatchMode=yes "$PI_HOST" "mkdir -p \"$PI_DIR\"" 2>/dev/null; then
  echo "$(date '+%F %T') Pi unreachable" >> "$LOG"; exit 0
fi
out=$(rsync -rt --delete --exclude '.*' -e "ssh -o ConnectTimeout=8 -o BatchMode=yes" "$STAGE/" "$PI_HOST:$PI_DIR/" 2>&1)
rc=$?
if [ $rc -ne 0 ]; then echo "$(date '+%F %T') rsync failed ($rc): $out" >> "$LOG"; fi
exit 0
