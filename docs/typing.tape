# The README's second GIF: plain keys become the symbols you'd write on paper, and a wrong
# step is answered in words. Rendered by .github/workflows/demo.yml (or: vhs docs/typing.tape).
Output docs/typing.gif

Set Shell "bash"
Set FontSize 17
Set Width 1300
Set Height 560
Set Padding 16
Set Theme "Catppuccin Mocha"
Set TypingSpeed 55ms

Hide
Type ": > /tmp/squares.qed && clear && qed /tmp/squares.qed" Enter
Sleep 25s
Show

Type "i"
Sleep 500ms
# plain keys: For all → ∀, in R → ∈ ℝ, ^2 → ²
Type "Claim (squares). For all x in R, if x > 2 then x^2 > 4." Enter
Sleep 1500ms
Type "Proof." Enter
Type "  Let x in R." Enter
Sleep 1s
Type "Suppose x > 2.  (H)" Enter
Sleep 1s
# a false step: refused, in words
Type "Then x < 1." Enter
Sleep 3500ms
Escape
Type "k"
Sleep 500ms
# a true line with a reason it doesn't rest on: flagged
Type "cc"
Type "Then x + 0 = x, by (H)."
Escape
Sleep 1s
# before flagging a reason, qed looks hard for a proof that does rest on it, which takes
# seconds on a slow CI runner: the GIF skips that wait and shows the answer
Hide
Sleep 25s
Show
Sleep 5s
# the real step, then the conclusion
Type "cc"
Type "Then x^2 > 2x, by (H)." Enter
Sleep 1500ms
Type "So x^2 > 4." Enter
Sleep 1s
Backspace 2
Type "qed"
Escape
Sleep 5s

Hide
Type ":q!" Enter
