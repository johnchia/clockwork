#!/bin/sh
# Does the engine still make exactly what it made before? Builds the songs one after another and compares the result:
#   sh check.sh save         with the version you trust checked out: writes down a fingerprint of every file it makes
#   sh check.sh compare      with the version to test checked out: says which files have changed since
# Both also compare the printed reports with reference/. Song files may follow; without them it takes every song here. For songs in another
# folder it uses the reference/ next to that folder.
# Fingerprints are only good on the computer that made them: another processor can round the last digit differently.
cd "$(dirname "$0")" || exit 1
MODE=$1
case "$MODE" in save|compare) shift;; *) sed -n '2,7s/^# \{0,1\}//p' "$0"; exit 2;; esac
[ $# -gt 0 ] || set -- songs/*.song
LIST=build/fingerprints.txt; REPORT=build/check-report.txt; mkdir -p build; touch "$LIST"; : > "$REPORT"; WRONG=0
[ "$MODE" = save ] || [ -s "$LIST" ] || { echo "no fingerprints yet: run  sh check.sh save  first, with the version you trust checked out"; exit 2; }
for SONG in "$@"; do
    NAME=$(basename "$SONG" .song); DIR=build/$NAME; mkdir -p "$DIR"; START=$(date +%s); FAILED=; CHANGED=; OTHER=
    FILES="mix.wav score.mid score.png render.log mix.log heard.log checks.log"          # in $DIR, whose name may have spaces or a * in it
    for FILE in $FILES; do rm -f "$DIR/$FILE"; done          # so that a file from an earlier run is never taken for a new one
    echo "== $SONG"
    for STEP in song render mix heard checks picture export_midi; do
        "${PYTHON:-python3}" -m clockwork.$STEP "$SONG" > "$DIR/$STEP.log" 2> "$DIR/$STEP.err" || { FAILED=$STEP; tail -n 3 "$DIR/$STEP.err"; break; }
    done
    TOOK=$(( $(date +%s) - START )) 
    if [ -n "$FAILED" ]; then echo "$NAME: FAILED in $FAILED after $TOOK s, see $DIR/$FAILED.err" | tee -a "$REPORT"; WRONG=1; continue; fi
    for STEP in render mix heard checks; do cmp -s "$DIR/$STEP.log" "$(dirname "$SONG")/../reference/$NAME/$STEP.log" || OTHER="$OTHER $STEP"; done
    if [ "$MODE" = save ]; then
        grep -vF "  $DIR/" "$LIST" > "$LIST.new"; for FILE in $FILES; do sha256sum "$DIR/$FILE"; done >> "$LIST.new"; mv "$LIST.new" "$LIST"; SAID="fingerprints saved"
    else
        for FILE in $FILES; do
            sha256sum "$DIR/$FILE" | grep -qxFf - "$LIST" || CHANGED="$CHANGED $FILE"
        done
        SAID="same as saved"
        if [ -n "$CHANGED" ]; then WRONG=1; SAID="CHANGED:$CHANGED"; grep -qF "  $DIR/" "$LIST" || SAID="NOT COMPARED, no fingerprints saved for it"; fi
    fi
    [ -n "$OTHER" ] && OTHER="reports that differ from reference/:$OTHER" || OTHER="reports as in reference/"
    echo "$NAME: $SAID; $OTHER ($TOOK s)" | tee -a "$REPORT"
done
echo; echo "== $MODE, $(git log -1 --format='%h %s' 2>/dev/null)"; cat "$REPORT"
[ $WRONG = 0 ] && echo "all well" || echo "something is different or failed, see above"
exit $WRONG
