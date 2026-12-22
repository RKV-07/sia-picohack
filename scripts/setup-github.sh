#!/usr/bin/env bash
# One-time setup: labels and weekly milestones for issue-driven collaboration.
# Usage: gh auth login && ./scripts/setup-github.sh [owner/repo]
# Safe to re-run: existing labels are updated (--force), existing milestones are skipped.
set -euo pipefail
REPO="${1:-RKV-07/sia-picohack}"

label() { gh label create "$1" --repo "$REPO" --color "$2" --description "$3" --force; }

# Type
label "type:task"      "1d76db" "Feature or unit of work that ends in a PR"
label "type:bug"       "d73a4a" "Something is broken"
label "type:spike"     "c5def5" "Time-boxed research; ends in a written answer"
label "type:decision"  "5319e7" "Architecture/process decision (ADR)"
label "type:docs"      "0075ca" "Documentation"

# Area (who usually picks it up is in docs/team/index.md)
label "area:planner"   "fbca04" "LLM scene planning"
label "area:rag"       "fbca04" "Retrieval / knowledge base for the planner"
label "area:validator" "fbca04" "Schema, template rules, repair, fallback"
label "area:assets"    "fbca04" "Tripo props and asset cache"
label "area:voice"     "fbca04" "TTS narration"
label "area:client"    "0e8a16" "Kotlin app: Spatial SDK, SpatialUI, compiler"
label "area:export"    "0e8a16" "Tour Director, 9:16 MP4, share sheet"
label "area:templates" "bfdadc" "Scene templates and curated content"
label "area:infra"     "bfdadc" "CI, repo, build, emulator setup"
label "area:docs"      "bfdadc" "Docs site"

# Priority
label "P0"             "b60205" "Blocks the demo; do now"
label "P1"             "d93f0b" "Needed for submission"
label "P2"             "fef2c0" "Nice to have; cut first at scope freeze"

# Status (the project board columns mirror these)
label "status:triage"  "ededed" "New; needs area, priority, milestone, owner"
label "status:blocked" "000000" "Waiting on another issue or external party"
label "good first issue" "7057ff" "Small and self-contained"

milestone() {
  local title="$1" due="$2" desc="$3"
  if gh api "repos/$REPO/milestones?state=all&per_page=100" --jq '.[].title' | grep -Fxq "$title"; then
    echo "milestone exists: $title"
  else
    gh api "repos/$REPO/milestones" -f title="$title" -f due_on="${due}T23:59:59Z" -f description="$desc" >/dev/null
    echo "milestone created: $title"
  fi
}

milestone "W1 Foundation"            2026-12-22 "Emulator smoke test, repo, capture spike, DSL v0"
milestone "W2 Scene compiler"        2026-12-29 "DSL -> SDK entities; 3 templates; station navigation"
milestone "W3 Frontier generation"   2027-01-05 "LLM planner, validator + repair, Tripo pipeline"
milestone "W4 Narration & interaction" 2027-01-12 "TTS, captions, multi-window, gaze/pinch, onboarding"
milestone "W5 Tour export"           2027-01-19 "Tour Director, 9:16 encoder, share sheet. SCOPE FREEZE"
milestone "W6 Curate & polish"       2027-01-26 "All 8 templates, showcase library, soak test"
milestone "W7 Ship"                  2027-01-31 "Demo video, APK release, README, Devpost submission"

echo "Done. Labels and milestones are set up on $REPO."
