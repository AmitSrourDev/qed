---
tags: [skill-creator]
max_turns: 30
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---

I use qed, my plain-language proof language checked by Lean (repo at ~/Projects/qed, the command is ~/Projects/qed/.venv/bin/qed). Write me a qed file proving two things: (1) for every integer n, n^2 - n is even; (2) for every real x, if x > 3 then x^2 - 2x > 3. Save it as parity.qed and make sure `qed check` verifies everything.
