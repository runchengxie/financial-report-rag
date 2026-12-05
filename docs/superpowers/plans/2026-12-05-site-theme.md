# Site Theme Plan

Goal: provide persistent System/Light/Dark appearance choices throughout the public site.
Architecture: a shared pre-paint inline initializer owns preference state, a native localized selector controls it, and semantic CSS tokens plus paired Shiki themes provide the palette.
Spec: ../specs/2026-12-05-site-theme-design.md

- [x] Add browser regressions for OS defaults, explicit persistence, locale/docs navigation, unavailable storage and keyboard selection.
- [x] Implement shared theme initialization and selector, locale strings and semantic light/dark palettes. Theme source excerpts, status badges and syntax highlighting.
- [x] Validate all routes, narrow screens, dark-mode replay states and contrast. Run required site/Python gates, inspect actual screenshots and obtain independent review.
- [ ] Integrate the passing reviewed PR, publish and verify exact deployed artifacts, then clean only this task.
