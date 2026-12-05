# Two-turn Memory Comparison Plan

Goal: make each recorded memory scenario visibly different immediately after selection.
Architecture: derive presentation annotations from the immutable records, render both turns in Astro, and separate memory case selection from the existing Agent stepper.
Spec: ../specs/2026-12-05-memory-comparison-design.md

- [x] Add and test a typed presentation helper for retained, changed, cleared and ambiguous intent states.
- [x] Render labeled two-turn cards with localized scenario explanations and cutoff markers. Keep Agent controls intact. Add responsive styles.
- [x] Update browser coverage to exercise all eight scenarios without clicking Next. Check keyboard input, first-answer retention, second-answer emptiness and narrow layouts.
- [x] Run all required gates and inspect actual EN/ZH desktop/mobile rendering. Independent review and fixes before integration.
- [ ] Merge the passing reviewed PR, verify deployment and clean only this task's branches/worktree.
