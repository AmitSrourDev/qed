# The README's demo GIF. Rendered by .github/workflows/demo.yml (or locally: vhs docs/demo.tape).
Output docs/demo.gif

Set Shell "bash"
Set FontSize 18
Set Width 1100
Set Height 520
Set Padding 20
Set Theme "Catppuccin Mocha"
Set TypingSpeed 45ms

Hide
Type ": > /tmp/demo.qed && clear && qed /tmp/demo.qed" Enter
Sleep 25s
Show

Type "i"
Type "2^10 > 1000" Enter
Sleep 1s
Type "all n in N: n^2 >= n + 1" Enter
Sleep 2s
Enter
Type "Claim. For every n in Z, if n is even then n^2 is even." Enter
Type "Proof." Enter
Type "  Let n in Z." Enter
Sleep 500ms
Type "Suppose n is even.  (H)" Enter
Sleep 500ms
Type "There is k in Z with n = 2k, by (H)." Enter
Sleep 500ms
Type "Take m = 2k^2." Enter
Sleep 500ms
Type "Then n^2 = (2k)^2 = 2(2k^2)." Enter
Backspace 2
Type "qed"
Escape
Sleep 5s

Hide
Type ":q!" Enter
