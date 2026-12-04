# The README's demo GIF. Rendered by .github/workflows/demo.yml (or locally: vhs docs/demo.tape).
Output docs/demo.gif

Set Shell "bash"
Set FontSize 16
Set Width 1500
Set Height 560
Set Padding 20
Set Theme "Catppuccin Mocha"
Set TypingSpeed 45ms

Hide
Type ": > /tmp/demo.qed && clear && qed /tmp/demo.qed" Enter
Sleep 25s
Show

Type "i"
# Plain keys turn into symbols as you type (all → ∀, in → ∈, R → ℝ, sum → ∑, * → ·, ^4 → ⁴);
# letter exponents are typed as superscripts.
Type "Claim (binomial theorem). For all n in N, for all a, b in R: (a + b)ⁿ = sum k in 0..n: choose(n, k)*aᵏ*b^(n - k)." Enter
Type "Proof." Enter
Type "  Let n in N." Enter
Sleep 500ms
Type "Let a, b in R." Enter
Sleep 500ms
Type "Then (a + b)ⁿ = sum k in 0..n: choose(n, k)*aᵏ*b^(n - k), by add_pow." Enter
Sleep 1s
Backspace 2
Type "qed" Enter
Enter
Type "Claim (Pascal, row 4). For all a, b in R: (a + b)^4 = b^4 + 4ab^3 + 6a^2b^2 + 4a^3b + a^4." Enter
Type "Proof." Enter
Type "  Let a, b in R." Enter
Sleep 500ms
Type "Then (a + b)^4 = sum k in 0..4: choose(4, k)*aᵏ*b^(4 - k), by binomial_theorem." Enter
Sleep 1s
Type "So (a + b)^4 = b^4 + 4ab^3 + 6a^2b^2 + 4a^3b + a^4." Enter
Sleep 1s
Backspace 2
Type "qed"
Escape
Sleep 5s

Hide
Type ":q!" Enter
