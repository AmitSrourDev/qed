# The README's demo GIF. Rendered by .github/workflows/demo.yml (or locally: vhs docs/demo.tape).
# A proof typed in plain keys as on paper; Lean answers each sentence on the right, the goal
# pane shows what is left to prove, and the Lean pane shows the theorem the sentences become.
Output docs/demo.gif

Set Shell "bash"
Set FontSize 16
Set Width 1400
Set Height 860
Set Padding 16
Set Theme "Catppuccin Mocha"
Set TypingSpeed 40ms

Hide
Type ": > /tmp/odd.qed && clear && qed /tmp/odd.qed" Enter
Sleep 25s
Type " t"
Sleep 1s
Show

Type "i"
Sleep 500ms
# typed in plain keys: for every → ∀, in N → ∈ ℕ, sum i in 0..n: → ∑ᵢ₌₀ⁿ, ^2 → ²
Type "Claim (odd numbers add up to a square). For every n in N, sum i in 0..n: (2i + 1) = (n + 1)^2." Enter
Sleep 1500ms
Type "Proof." Enter
Type "  Let n in N." Enter
Sleep 1500ms
Type "By induction on n." Enter
Sleep 2s
Type "Base case (n = 0): sum i in 0..0: (2i + 1) = (0 + 1)^2." Enter
Sleep 2s
Type "Induction step: Let k in N and suppose sum i in 0..k: (2i + 1) = (k + 1)^2.  (IH)" Enter
# the goal pane: (IH), and what is left to show for k + 1
Sleep 4s
Type "  Then sum i in 0..k+1: (2i + 1) = (k + 1)^2 + (2(k + 1) + 1) = (k + 2)^2, by (IH)." Enter
Sleep 2s
Backspace 4
Type "qed"
Escape
Sleep 1500ms
# back on the last sentence: its Lean (a calc chain) is highlighted
Type "k"
Sleep 6s

Hide
Type ":q!" Enter
