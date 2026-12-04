# Template: the release workflow fills in @VERSION@ and @SHA256@ and pushes it to
# github.com/AmitSrourDev/homebrew-tap as Formula/qed.rb.
class Qed < Formula
  include Language::Python::Virtualenv

  desc "Math proofs written as on paper, checked by Lean 4 + Mathlib, in a vim-keyed editor"
  homepage "https://github.com/AmitSrourDev/qed"
  url "https://files.pythonhosted.org/packages/source/q/qed-lean/qed_lean-@VERSION@.tar.gz"
  sha256 "@SHA256@"
  license "MIT"

  depends_on "elan-init"
  depends_on "python@3.13"

  resource "prompt-toolkit" do
    url "https://files.pythonhosted.org/packages/7d/ea/39b988c938f75cb75d7045b5c69f8bfed47ee2152c8837fb403de29d6fb8/prompt_toolkit-3.0.53.tar.gz"
    sha256 "9ec8a0ad96d5c56148b3f914aa79c1564c3fde5d2e6b876e7bc327e353cf8fa6"
  end

  resource "wcwidth" do
    url "https://files.pythonhosted.org/packages/26/a7/47de4acf6d05145685a9c8ac9de666af935a1cf491197e8add76d4c4f21d/wcwidth-0.9.6.tar.gz"
    sha256 "17ed780897b9dcc95eb71324425b2bc0500a6f4d4f2461db6ac4fd212daa3f3c"
  end

  def install
    virtualenv_install_with_resources
  end

  def caveats
    <<~EOS
      qed needs Lean and Mathlib (~6 GB, once):
        qed setup
      then:
        qed tutor
    EOS
  end

  test do
    assert_match "translate", shell_output("#{bin}/qed --help")
    (testpath/"t.qed").write("2 + 3*4\n")
    assert_match "#eval (2 : ℤ) + 3 * 4", shell_output("#{bin}/qed translate t.qed")
  end
end
