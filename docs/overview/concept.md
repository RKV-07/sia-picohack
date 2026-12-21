# The concept

## The problem

Abstract concepts such as recursion, mitosis, mortgage amortization or black holes are hard to learn
from flat text and diagrams. The hard part is **structure**: what contains what, what happens first,
and how the pieces scale.

Students already share study material at huge scale (StudyTok, Quizlet links, group chats), but what
they share is flat: a slide, a card, a screenshot. Nothing lets a classmate *stand inside* the idea.

## The idea

The app rests on the **method of loci**, a long-established memory technique: we remember things
better when we attach them to places along a route. In a headset, scale and 3D structure *are* the
explanation, not decoration.

| Concept | Place | What you see |
|---|---|---|
| Recursion | **Stack Tower** | Each call adds a floor. Reach the base case on the roof, then ride the return values back down. |
| Binary search | **Halving Hall** | A corridor of sorted doors. Each comparison darkens the half you can ignore. |
| Hash table | **Locker Wall** | A key hashes to a locker number. A collision hangs on a chain under the same door. |
| BFS | **Room Network** | Rooms light up ring by ring from where you stand. |

Four more templates cover merge sort, linked lists, BSTs, and Big-O growth — see all 8 in the
[Template catalog](templates.md).

## The share loop

One tap exports a **30-second, auto-directed tour video** (9:16, burned-in captions, narration). The
recipient learns the concept from the video itself, which is why it gets forwarded to the study group.
Every generated scene is a piece of content; every share brings in a new learner.

!!! note "Judging"
    Virality is not a scored criterion, so the share loop is presented as a product feature
    (the export flow) inside the demo video.

## The agentic symmetry

The app is **built** by an agent loop (Claude Code + the PICO CLI: plan, generate, validate, run in
the emulator). At **run time** it builds worlds with the same loop: plan with an LLM, validate against
the DSL, compile, render.
