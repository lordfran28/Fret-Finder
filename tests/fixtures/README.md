# Fixtures

One small page per bug, each a cut-down song page that would have caught it. `python3 tests/run.py` opens them in
headless Chromium (start `python3 -m http.server 8231 --bind 127.0.0.1` in the top folder first) and also reads
every page on the shelf for the faults that need no browser.

- `low-option.html`: 240 diagrams in one low-option group. A tap on the first arrow must answer at once and switch
  them all, and no list may draw the same grip twice (27 December 2026).
- `no-viewport.html`: a locked copy's page without a viewport tag; `locked-page.js` must add one (27 December 2026).
