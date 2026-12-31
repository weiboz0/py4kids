"""Short-answer variants: the same question with generated values (design 018; plan sav-001).

- `spec`: `variants.yaml` and the operator lexicon, loaded and validated (D2);
- `draw`: the seeded sampler, the generators' only source of chance (D2);
- `markdown`: slots, and a statement's learner-visible text with each character's origin (D3.1);
- `commands`, `netlists` and `programs`: the three kinds of fence that may hold slots (D3.1, D2);
- `operators`: the expressions whose operators may be slots (D2);
- `match`: the texts the grader would accept, found in a visible text (D3.1);
- `confine` and `child`: a generator family run in a confined subprocess (D10);
- `build`: the generation loop, `book_variants` (D3);
- `check`: `variants-check`, the presence check, the independence scans and the listings (D3.5, D7,
  D10);
- `view`: the working tree without the generators, where solution notebooks run (D10).
"""
