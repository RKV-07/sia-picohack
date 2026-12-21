# Tour Director & export

Stages 7–8. Turns a walkable scene into a **30-second, 9:16 MP4** with burned-in captions and
narration, then opens the Android share sheet.

**Runs in:** `client/` · **Owner:** `area:export` · **Contract:** `client/README.md`, `tour` field in [Scene DSL](scene-dsl.md)

## Tour Director

- Each template defines its camera paths (`tour.path`, e.g. `ascend_then_descend`).
- Time budget: 30 s split across ≤ 6 stations (starting baseline: `30 ÷ station_count` seconds per stop, later weighted by narration length).
- Output: a timeline of camera keyframes, caption cues, and audio clips.

## Capture: plan A vs plan B

The W1 spike decides which plan we build. Track it in a `type:spike` issue and record evidence
using the [Spike note template](../templates/spike-note.md).

=== "Plan A: off-screen render"

    Render the camera path off-screen and feed frames to **MediaCodec**; mux with narration audio.
    Best quality; depends on frame capture being exposed on the emulator.

=== "Plan B: keyframe composite"

    Capture still frames at camera keyframes, then composite stills + captions + narration into a
    9:16 MP4 (Ken Burns-style motion). Works even if live capture isn't available.

## Share

Standard Android share intent with the MP4 (`video/mp4`) via a `FileProvider` URI.

**Previous:** [Scene compiler (client)](compiler.md) · **Next:** [Decisions](../decisions/index.md)
