#!/usr/bin/env bash
# (17 Dec 2026) ELEMER in Clawfield: start the world (paused: ELEMER steps it, one tick per moment), let the three
# bodies live N moments (they go on from their saved lives and the saved world), save both, write the reports.
#   ./grid.sh [moments]            default 86400; 43200 for grid_life12 (six bodies: about the same time)
#   BODIES=A,B,C                   the bodies (grid_life12: A,B,C,D,E,F; A D relief, B E relief at random, C F answer)
# 86400 moments are as many as a 6-hour island session; here they take about 50 minutes.
# Settings (environment):
#   CLAWFIELD=~/IslandAdventures   the Clawfield checkout (csikiati/IslandAdventures, main)
#   LUNE=lune                      the Lune runtime (https://github.com/lune-org/lune/releases)
#   LIFE=grid_life18               (27 Dec) the mouth is a sense too (KIND=9); six new bodies in a sixth world. A D E relief,
#                                  B C F relief at random; the mouth of A B tells of their own thirst, that of E F
#                                  partly (0.6), that of C D dries and wets at times of its own (default)
#        grid_life19               (27 Dec) the same world, minds, teachers and mouths as grid_life18, but a hand that goes
#                                  toward something can be chosen only while it is in sight (KIND=10): each body can be
#                                  compared with itself as the ninth kind
#        grid_life17               (26 Dec) the six bodies of grid_life16 go on, copied, with their teachers changed over:
#                                  A C E get relief, B D F get it at random
#        grid_life16               (25 Dec) an intention that lasts: an aimed act goes on until it is there or another is
#                                  chosen (KIND=8); six new bodies in a fifth world: B D F relief, A C E relief at random
#        grid_life15               (25 Dec) relief credited to the last few acts, not only the last (KIND=7); six new bodies
#                                  in a fourth world: A C E relief, B D F relief at random
#        grid_life14               (24 Dec) a dry mouth, hands that feel water and fruit in reach, a fill of water (KIND=6); six
#                                  new bodies in a third world: C F relief, A D relief at random, B E answer
#        grid_life13               (23 Dec) six other bodies in another world, the same kind (KIND=5), the teachers handed
#                                  round: B E relief, C F relief at random, A D answer
#        grid_life12               (22 Dec) the fifth kind (KIND=5), after the audit: six bodies, two to each teacher; needs
#                                  that press harder as they grow; sleep at night; puddles that can be seen
#        grid_life11               (21 Dec) the fourth kind (KIND=4): as the third, with each hand's relief counted
#                                  against its own usual at a choice
#        grid_life10               (20 Dec) the third kind (KIND=3): as the second, with relief learned slowly and
#                                  passed back along the chain of acts
#        grid_life9                (19 Dec) the second kind of life (KIND=2): an eye for what lasts, aimed steps,
#                                  relief over a longer horizon
#        grid_life8                the first kind, with a stomach of fixed size (KIND=1)
#        grid_life3                (17 Dec) three new lives; bodies never die and pay a tenth of the effort
#        grid_life2                bodies that never die, at full effort (worn out: energy 6-12 of 100)
#        grid_life1                the first three lives (A answer + relief, B relief at random, C answer only),
#                                  whose bodies died of thirst every ~5000 moments
#   SEED=1                         the world's seed, used only the first time (later the saved world goes on)
#   PORT=4780
set -euo pipefail
cd "$(dirname "$0")"
PORT=${PORT:-4780}; PY=${PY:-.venv/bin/python}; LIFE=${LIFE:-grid_life18}
if [ "$LIFE" = grid_life13 ]; then
  SEED=${SEED:-2}; MINDS=${MINDS:-700001}; TEACHERS=${TEACHERS:-A=answer,B=relief,C=random,D=answer,E=relief,F=random}
fi
if [ "$LIFE" = grid_life14 ]; then
  SEED=${SEED:-3}; MINDS=${MINDS:-1400001}; TEACHERS=${TEACHERS:-A=random,B=answer,C=relief,D=random,E=answer,F=relief}
fi
if [ "$LIFE" = grid_life15 ]; then
  SEED=${SEED:-4}; MINDS=${MINDS:-2100001}; TEACHERS=${TEACHERS:-A=relief,B=random,C=relief,D=random,E=relief,F=random}
fi
if [ "$LIFE" = grid_life16 ]; then
  SEED=${SEED:-5}; MINDS=${MINDS:-2800001}; TEACHERS=${TEACHERS:-A=random,B=relief,C=random,D=relief,E=random,F=relief}
fi
if [ "$LIFE" = grid_life17 ]; then
  SEED=${SEED:-5}; TEACHERS=${TEACHERS:-A=relief,B=random,C=relief,D=random,E=relief,F=random}; HANDOVER=1
  if [ ! -d elemer/grid_life17 ]; then                # the same six bodies and their world, copied; grid_life16 stays as it is
    for f in world.json {A,B,C,D,E,F}/life.pkl; do
      [ -f "elemer/grid_life16/$f" ] || { echo "grid_life17 goes on from grid_life16, and elemer/grid_life16/$f is missing."; exit 1; }
    done
    echo "Copying the six lives and their world from grid_life16 ..."
    rm -rf elemer/.grid_life17; mkdir -p elemer/.grid_life17/{A,B,C,D,E,F}
    cp elemer/grid_life16/world.json elemer/.grid_life17/
    for b in A B C D E F; do cp "elemer/grid_life16/$b/life.pkl" "elemer/.grid_life17/$b/"; done
    mv elemer/.grid_life17 elemer/grid_life17
  fi
fi
if [ "$LIFE" = grid_life18 ] || [ "$LIFE" = grid_life19 ]; then
  SEED=${SEED:-6}; MINDS=${MINDS:-3500001}; TEACHERS=${TEACHERS:-A=relief,B=random,C=random,D=relief,E=relief,F=random}
  MOUTHS=${MOUTHS:-A=1,B=1,C=0,D=0,E=0.6,F=0.6}
fi
case "$LIFE" in grid_life19) KIND=${KIND:-10} ;; grid_life18) KIND=${KIND:-9} ;; grid_life16|grid_life17) KIND=${KIND:-8} ;; grid_life15) KIND=${KIND:-7} ;; grid_life14) KIND=${KIND:-6} ;; grid_life12|grid_life13) KIND=${KIND:-5} ;; grid_life11) KIND=${KIND:-4} ;; grid_life10) KIND=${KIND:-3} ;; grid_life9) KIND=${KIND:-2} ;; *) KIND=${KIND:-1} ;; esac
if [ "$KIND" -ge 5 ]; then N=${1:-43200}; BODIES=${BODIES:-A,B,C,D,E,F}; else N=${1:-86400}; BODIES=${BODIES:-A,B,C}; fi
CLAWFIELD=${CLAWFIELD:-$HOME/IslandAdventures}; LUNE=${LUNE:-lune}; SEED=${SEED:-1}
[ -f "$CLAWFIELD/main.luau" ] || { echo "Clawfield not found at $CLAWFIELD (set CLAWFIELD=...)"; exit 1; }
command -v "$LUNE" > /dev/null || [ -x "$LUNE" ] || { echo "Lune not found (set LUNE=/path/to/lune)"; exit 1; }
OUT="elemer/$LIFE"; SES="$OUT/sessions/$(date +%F_%H%M)"
mkdir -p "$SES"
WORLD="$PWD/$OUT/world.json"
OP=$(head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \n')
ARGS=(serve --port "$PORT" --paused --operator "$OP" --no-config --quiet --seed "$SEED" --save "$WORLD")
if [ -f "$WORLD" ]; then ARGS+=(--resume "$WORLD"); echo "The world goes on from where it was left ($LIFE)."
else echo "A new world (seed $SEED)."; fi
(cd "$CLAWFIELD" && exec setsid "$LUNE" run main.luau "${ARGS[@]}") > "$SES/world.log" 2>&1 &
WPID=$!
trap 'kill $WPID 2>/dev/null || true' EXIT
for i in $(seq 1 60); do curl -s "http://127.0.0.1:$PORT/health" > /dev/null && break; sleep 1; done
echo "Clawfield is up (paused; ELEMER steps it). To watch (it slows the run): http://127.0.0.1:$PORT/live?token=$OP"
if [ -f "$OUT/A/life.pkl" ]; then echo "The bodies ($BODIES) wake up and go on with their lives ($LIFE)."
else echo "New lives begin ($BODIES), each in a body of its own ($LIFE)."; fi
trap '' INT
"$PY" elemer/elemer_grid.py --endolexis endolexis --url "http://127.0.0.1:$PORT" --operator "$OP" --moments "$N" \
    --out "$OUT" --session "$SES" --bodies "$BODIES" --teachers "${TEACHERS:-}" --mouths "${MOUTHS:-}" ${HANDOVER:+--hand-over} --mind-seed "${MINDS:-1}" --kind "$KIND" --world-save "$WORLD" 2>&1 | tee "$SES/run.log"
kill $WPID 2>/dev/null || true; wait $WPID 2>/dev/null || true
trap - EXIT INT
"$PY" - "$SES" "$BODIES" <<'EOF'
import json, sys
from pathlib import Path
for b in sys.argv[2].split(","):
    p = Path(sys.argv[1]) / b / "session_report.json"
    if not p.exists():
        continue
    r = json.loads(p.read_text())
    print(f"\n=== body {b} ===")
    print("Reading while active:", {k: v["read_when_active"] for k, v in r["reading"].items()})
    print("Make-believe:", r["drift_read_make_believe"])
    print("Acting:", r["acting"])
    print("Eating:", r["eating"], "| drinking:", r["drinking"])
    print("Body:", r["body"])
    print("Weather:", r["weather"], "| company:", r["company"])
    print("Places:", r.get("places"))
    print("Wellbeing:", r.get("wellbeing"))
    if r.get("audit"):
        print("Audit:", r["audit"])
    if r.get("returns"):
        print("Returns:", r["returns"])
    # (27 Dec 2026) the few numbers a series is judged by, in one line
    swap, known = (r.get("audit") or {}).get("swap") or {}, (r.get("audit") or {}).get("known") or {}

    def points(hand, *needs):
        for need in needs:
            w = (swap.get(hand) or {}).get(need)
            if w:
                return f"{100 * (w[1] - w[0]):+.0f}"
        return "-"

    def read(need):
        v = (known.get(need) or {}).get("0.3-1.0", [None])[0]
        return "-" if v is None else f"{100 * v:.0f}%"
    if swap:
        print("In short: thirst moves going to water by", points("Toward-water", "thirst_and_mouth", "thirst"), "points, drinking by",
              points("Drink", "thirst_and_mouth", "thirst"), "| hunger moves eating by", points("Eat", "hunger"),
              "| read when at 0.3 or more: thirst", read("thirst"), "hunger", read("hunger"), "(slow control", read("slow") + ")")
EOF
(cd "$SES" && tar czf "upload_$(basename "$SES").tgz" run.log world.log */session_report.json */acts.jsonl */moments.jsonl */where.jsonl) \
    && echo && echo "To upload: $SES/upload_$(basename "$SES").tgz"
