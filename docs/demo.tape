# The README's demo GIF. Rendered by .github/workflows/demo.yml (or locally: vhs docs/demo.tape).
Output docs/demo.gif

Set Shell "bash"
Set FontSize 16
Set Width 1500
Set Height 380
Set Padding 20
Set Theme "Catppuccin Mocha"
Set TypingSpeed 45ms

Hide
Type ": > /tmp/demo.qed && clear && qed /tmp/demo.qed" Enter
Sleep 25s
Show

Type "i"
Type "# legs (a, b) and (c, d) at a right angle; hypotenuse (a + c, b + d)" Enter
Type "Claim (Pythagoras). For all a, b, c, d in R, if ac + bd = 0 then (a + c)^2 + (b + d)^2 = a^2 + b^2 + c^2 + d^2." Enter
Sleep 1s
Type "Proof." Enter
Type "  Let a, b, c, d in R." Enter
Sleep 500ms
Type "Suppose ac + bd = 0.  (H)" Enter
Sleep 500ms
Type "Then (a + c)^2 + (b + d)^2 = a^2 + b^2 + c^2 + d^2 + 2(ac + bd) = a^2 + b^2 + c^2 + d^2, by (H)." Enter
Sleep 1s
Backspace 2
Type "qed"
Escape
Sleep 5s

Hide
Type ":q!" Enter
