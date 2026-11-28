"""Every piece of notation qed knows, in one place.

The palette (Ctrl-k / Space n), K, live typing and :help all read this list, so a symbol
added here is typeable, searchable and explained everywhere at once.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Notation:
    symbol: str  # what you see
    typed: str  # what you type
    name: str  # what it's called (searched)
    meaning: str
    example: str = ""
    category: str = ""
    insert: str = ""  # text the palette inserts, if not the symbol (templates)
    keywords: str = ""  # extra search words

    def text_to_insert(self, ascii: bool) -> str:
        if self.insert:
            return self.insert
        return self.typed if ascii else self.symbol


def _n(category: str, rows: list[tuple]) -> list[Notation]:
    return [Notation(*row[:4], row[4] if len(row) > 4 else "", category, *row[5:]) for row in rows]


GREEK = [  # (word, letter). π is the number pi; Σ and Π are taken by sums and products.
    ("alpha", "α"), ("beta", "β"), ("gamma", "γ"), ("delta", "δ"), ("epsilon", "ε"), ("zeta", "ζ"),
    ("eta", "η"), ("theta", "θ"), ("iota", "ι"), ("kappa", "κ"), ("lambda", "λ"), ("mu", "μ"),
    ("nu", "ν"), ("xi", "ξ"), ("rho", "ρ"), ("sigma", "σ"), ("tau", "τ"), ("phi", "φ"), ("chi", "χ"),
    ("psi", "ψ"), ("omega", "ω"), ("Gamma", "Γ"), ("Delta", "Δ"), ("Theta", "Θ"), ("Lambda", "Λ"),
    ("Phi", "Φ"), ("Psi", "Ψ"), ("Omega", "Ω"),
]

CATALOG: list[Notation] = [
    *_n("Logic", [
        ("∀", "all", "for all", "true for every value; the opponent picks → take", "∀ x ∈ ℝ: x² ≥ 0", "", "forall every each any universal"),
        ("∃", "some", "there exists", "true for at least one value; you pick → pick", "∃ n ∈ ℕ: n·n = 49", "", "exists exist some witness"),
        ("→", "=>", "implies", "if … then …; prove it with assume", "x > 2 → x + 1 > 3", "", "implies if then arrow ->"),
        ("↔", "<=>", "if and only if", "two directions; prove it with split", "x + 1 > 3 ↔ x > 2", "", "iff equivalent"),
        ("∧", "and", "and", "both are true; prove it with split", "x > 0 ∧ x < 1", "", "conjunction"),
        ("∨", "or", "or", "at least one is true; prove it with left / right", "x = 1 ∨ x = 2", "", "disjunction"),
        ("¬", "not", "not", "is false; prove it by assuming it and reaching False", "¬(x < 0)", "", "negation"),
    ]),
    *_n("Comparisons", [
        ("=", "==", "equals", "the same value", "2 + 2 = 4", "", "equal equality"),
        ("≠", "!=", "not equal", "different values", "4 ≠ 5", "", "unequal different"),
        ("<", "<", "less than", "", "3 < 5"),
        ("≤", "<=", "at most", "less than or equal", "5 ≤ 5", "", "le leq less equal"),
        (">", ">", "greater than", "", "5 > 3"),
        ("≥", ">=", "at least", "greater than or equal", "x² ≥ 0", "", "ge geq greater equal"),
        ("∣", "dvd", "divides", "a ∣ b: b = a·c for some integer c", "3 ∣ 12", "", "divisible divisor factor"),
        ("≡", "equiv", "congruence modulo n", "a ≡ b (mod n): n divides a − b (same remainder)", "17 ≡ 2 (mod 5)", "", "congruence modular mod remainder class coset"),
        ("a ≡ b (mod n)", "a equiv b (mod n)", "congruence template", "", "", "equiv  (mod n)", "congruence modulo template"),
    ]),
    *_n("Chains", [
        ("a = b = c", "a == b == c", "chain of equalities", "means a = b and b = c (so also a = c)", "1 + 1 = 2 = 2·1", "", "chain transitive several equal"),
        ("0 < x ≤ 1", "0 < x <= 1", "chain of inequalities", "0 < x and x ≤ 1; keep one direction", "∀ x ∈ ℝ: 0 < x ≤ 1 → x² ≤ x", "", "chain between range interval"),
        ("x ∈ A ⊆ B", "x in A sub B", "membership then inclusion", "x ∈ A and A ⊆ B (∈ only at the start)", "", "", "chain element subset"),
        ("A ⊆ B ⊆ C", "A sub B sub C", "chain of subsets", "A ⊆ B and B ⊆ C", "A ∩ B ⊆ A ⊆ A ∪ B", "", "chain subset nested"),
        ("a ∣ b ∣ c", "a dvd b dvd c", "chain of divisibility", "a ∣ b and b ∣ c", "2 ∣ 4 ∣ 12", "", "chain divides"),
        ("a ≡ b ≡ c (mod n)", "a equiv b equiv c (mod n)", "chain of congruences", "one modulus for the whole chain", "17 ≡ 5 ≡ 2 (mod 3)", "", "chain congruence mod"),
        ("P ↔ Q ↔ R", "P <=> Q <=> R", "chain of equivalences", "the statements are all equivalent: P ↔ Q and Q ↔ R", "", "", "chain iff equivalent tfae"),
        ("U ⊆ W ⊆ V", "span {u} sub span {u, v}", "chain of subspaces", "subspaces nested by inclusion (Lean writes ≤)", "span {u} ⊆ span {u, v} ⊆ span {u, v, w}", "", "chain subspace span linear algebra"),
    ]),
    *_n("Sets", [
        ("∈", "in", "element of", "is a member of", "x ∈ A", "", "member belongs element in"),
        ("∉", "notin", "not an element of", "is not a member of", "0 ∉ A", "", "not member"),
        ("⊆", "sub", "subset", "every member of A is in B", "A ⊆ B", "", "subset contained included"),
        ("∩", "cap", "intersection", "members of both", "A ∩ B", "", "intersect both and"),
        ("∪", "cup", "union", "members of either", "A ∪ B", "", "union either or"),
        ("⊂", "ssub", "proper subset", "A ⊆ B and A ≠ B", "A ⊂ B → A ⊆ B", "", "strict proper subset"),
        ("∅", "empty", "empty set", "the set with no members", "∅ ⊆ A", "", "emptyset nothing void"),
        ("{x ∈ S | P}", "{x in S | P}", "set-builder", "the members of S with property P", "{n ∈ ℤ | n > 0}", "{x in Z | x > 0}", "set builder such that condition"),
        ("{a, b, c}", "{a, b, c}", "set of listed elements", "a set given by its members", "{1, 2, 3}", "{1, 2, 3}", "list finite set"),
        ("{u₁, …, uₙ}", "{u_1, ..., u_n}", "set of u₁ to uₙ", "the members of a sequence u from index 1 to n", "∀ v ∈ {u₁, …, uₙ}: v ≠ 0", "{u_1, ..., u_n}", "ellipsis dots family range"),
        ("A ∖ B", "A setminus B", "set difference", "the members of A that are not in B", "A ∖ B ⊆ A", "", "difference minus without"),
        ("Aᶜ", "A^c", "complement", "everything (of the type) that is not in A", "x ∈ Aᶜ ⇔ x ∉ A", "", "complement not outside"),
        ("Set(ℤ)", "Set(Z)", "type of sets", "a set of integers (use as: all A in Set(Z))", "∀ A B ∈ Set(ℤ): A ∩ B ⊆ A", "Set(Z)", "type sets"),
    ]),
    *_n("Functions", [
        ("f ∘ g", "f circ g", "composition", "first g, then f: (f ∘ g)(x) = f(g(x))", "(f ∘ g)(1) = f(g(1))", "", "composition compose after"),
        ("f is injective", "f is injective", "injective (one-to-one)", "different inputs give different outputs: f(a) = f(b) ⇒ a = b", "", "", "injective one-to-one 1-1"),
        ("f is surjective", "f is surjective", "surjective (onto)", "every y is reached: for every y there is x with f(x) = y", "", "", "surjective onto"),
        ("f is bijective", "f is bijective", "bijective", "injective and surjective: every y is reached exactly once", "", "", "bijective one-to-one correspondence invertible"),
        ("f(A)", "f(A)", "image of a set", "{f(x) | x ∈ A}: every value f takes on A", "", "", "image set"),
        ("f⁻¹(B)", "f^-1(B)", "preimage", "{x | f(x) ∈ B}: everything f sends into B (f need not be invertible)", "", "", "preimage inverse image"),
    ]),
    *_n("Number systems", [
        ("ℕ", "N", "natural numbers", "0, 1, 2, 3, …", "∀ n ∈ ℕ: n ≥ 0", "", "naturals nat whole"),
        ("ℤ", "Z", "integers", "…, −1, 0, 1, …", "∀ n ∈ ℤ: n + 0 = n", "", "integers int"),
        ("ℚ", "Q", "rational numbers", "fractions", "7/2 ∈ ℚ", "", "rationals fractions"),
        ("ℝ", "R", "real numbers", "every number on the line", "∀ x ∈ ℝ: x² ≥ 0", "", "reals real"),
        ("ℂ", "C", "complex numbers", "", "", "", "complex"),
        ("ℝ³", "R^3", "vectors in ℝ³", "lists of 3 real numbers", "∀ v ∈ ℝ³: v + 0 = v", "", "vector space rn"),
    ]),
    *_n("Arithmetic", [
        ("·", "*", "times", "multiplication", "2·x", "", "multiply product times"),
        ("/", "/", "divided by", "exact fractions: 7/2 stays 7/2", "7/2 + 1/2"),
        ("x²", "x^2", "power", "digits after ^ become superscripts", "x² + y²", "", "square power exponent superscript"),
        ("xⁿ", "x^n", "power with a variable", "stays as x^n while typing; shown as xⁿ in goals", "2^n ≥ n + 1", "", "exponent"),
        ("√", "sqrt", "square root", "", "√2", "", "root radical"),
        ("π", "pi", "pi", "3.14159…", "π > 3", "", "pi circle"),
        ("!", "!", "factorial", "5! = 5·4·3·2·1", "5!", "", "factorial"),
        ("mod", "mod", "remainder", "17 mod 5 = 2", "17 mod 5", "", "modulo remainder"),
        ("|x|", "abs(x)", "absolute value", "distance from 0; for a matrix, |A| is its determinant", "abs(-3) = 3", "abs(x)", "absolute modulus"),
        ("gcd(a, b)", "gcd(a, b)", "greatest common divisor", "the largest number that divides both", "gcd(12, 18) = 6", "gcd(a, b)", "gcd divisor"),
        ("lcm(a, b)", "lcm(a, b)", "least common multiple", "the smallest positive number both divide", "lcm(4, 6) = 12", "lcm(a, b)", "lcm multiple"),
        ("max(a, b)", "max(a, b)", "maximum", "the larger of a and b", "max(2, 5) = 5", "max(", "maximum larger bigger"),
        ("min(a, b)", "min(a, b)", "minimum", "the smaller of a and b", "min(2, 5) = 2", "min(", "minimum smaller"),
        ("⌊x⌋", "floor x", "floor", "the largest integer ≤ x", "floor 2.7 = 2", "floor ", "floor round down integer part"),
        ("⌈x⌉", "ceil x", "ceiling", "the smallest integer ≥ x", "ceil 2.1 = 3", "ceil ", "ceiling round up"),
        ("choose(n, k)", "choose(n, k)", "binomial coefficient", "the ways to pick k things out of n: n! / (k!·(n − k)!)", "choose(5, 2) = 10", "choose(", "binomial combinations n choose k"),
        ("fib n", "fib n", "Fibonacci number", "0, 1, 1, 2, 3, 5, 8, …: each is the sum of the two before", "fib 10 = 55", "fib ", "fibonacci sequence"),
        ("x is positive", "x is positive", "positive, negative, …", "x > 0; likewise negative (< 0), nonnegative (≥ 0), nonpositive (≤ 0), nonzero (≠ 0), zero (= 0)", "", "", "positive negative nonnegative nonzero sign"),
    ]),
    *_n("Sums", [
        ("∑ᵢ₌₀ⁿ", "sum i in 0..n:", "sum from 0 to n", "add up for i = 0, 1, …, n (drawn when you type the :)", "∑ᵢ₌₀ⁿ i", "sum i in 0..n: ", "sigma summation total"),
        ("∑ᵢ₌₁ⁿ", "sum i in 1..n:", "sum from 1 to n", "add up for i = 1, …, n", "∑ᵢ₌₁ⁿ i²", "sum i in 1..n: ", "sigma summation"),
        ("∑ i ∈ 0..<n", "sum i in 0..<n:", "sum up to n − 1", "add up for i = 0, …, n − 1", "", "sum i in 0..<n: ", "sigma exclusive"),
    ]),
    *_n("Subscripts & sequences", [
        ("x₁", "x_1", "subscript number", "a separate variable named x one", "∀ x₁ x₂ ∈ ℝ: …", "", "subscript index small number lower"),
        ("xₙ", "x_n", "subscript letter", "a, e, h, i, j, k, l, m, n, o, p, r, s, t, u, v, x work", "", "", "subscript index"),
        ("u : ℕ → ℝ", "u in N -> R", "a sequence", "u₀, u₁, u₂, …; then uᵢ means the i-th term", "∀ u ∈ ℕ → ℝ: …", "", "sequence family indexed list function"),
        ("i ∈ 1..n", "i in 1..n", "index range", "i = 1, 2, …, n (use after ∀ or ∃)", "∀ i ∈ 1..n: uᵢ ≠ 0", "", "range from to between"),
        ("…", "...", "and so on", "only inside {u₁, …, uₙ}", "{u₁, …, uₙ}", "", "ellipsis dots"),
    ]),
    *_n("Vectors & matrices", [
        ("[1, 2, 3]", "[1, 2, 3]", "vector", "a list of numbers (a vector in ℚ³ or ℝ³)", "[1, 2] + [3, 4]", "[1, 2, 3]", "vector tuple list column"),
        ("[1, 2; 3, 4]", "[1, 2; 3, 4]", "matrix", "rows separated by ; (2 rows, 2 columns here)", "det [1, 2; 3, 4] = -2", "[1, 2; 3, 4]", "matrix array table rows columns"),
        ("2×2 matrix", "[a, b;\n c, d]", "2×2 matrix over two lines", "a matrix may continue on the next lines until ] closes it", "", "[0, 0;\n 0, 0]", "multiline layout grid template two"),
        ("3×3 matrix", "[…; …; …]", "3×3 matrix template", "inserts a 3×3 grid of zeros to fill in", "", "[0, 0, 0;\n 0, 0, 0;\n 0, 0, 0]", "template three grid"),
        ("Aᵀ", "A^T", "transpose", "rows become columns", "(Aᵀ)ᵀ = A", "", "transpose"),
        ("A⁻¹", "A^-1", "inverse", "A·A⁻¹ = A⁻¹·A = 1 (for a function, f⁻¹(B) is the preimage)", "A·A⁻¹", "", "inverse invert"),
        ("A·v", "A*v", "matrix times vector", "also A·B for two matrices", "[1, 2; 3, 4]·[1, 1]", "", "multiply product"),
        ("det", "det", "determinant", "also written |A|", "det [1, 2; 3, 4] = -2", "det ", "determinant"),
        ("I₃", "I_3", "identity matrix", "1 on the diagonal, 0 elsewhere (any size: I_2, I_4, …)", "det I₃ = 1", "", "identity unit eye"),
        ("Mat(2, 2, ℝ)", "Mat(2, 2, R)", "type of matrices", "2×2 real matrices (use as: all A in Mat(2, 2, R))", "", "Mat(2, 2, R)", "matrix type"),
        ("span", "span", "span", "all linear combinations", "[3, 5] ∈ span {[1, 1], [1, 2]}", "span ", "linear combination generated"),
        ("independent", "independent", "linearly independent", "no nontrivial combination gives 0", "independent [[1, 0], [0, 1]]", "independent ", "linear independence"),
        ("dependent", "dependent", "linearly dependent", "some combination with not all coefficients 0 gives 0 (not independent)", "", "", "dependent linear"),
        ("rank A", "rank A", "rank", "the number of independent columns (the same as of rows)", "rank I₃ = 3", "rank ", "rank dimension column space"),
        ("trace A", "trace A", "trace", "the sum of the diagonal entries", "trace [1, 2; 3, 4] = 5", "trace ", "trace diagonal sum"),
    ]),
    *_n("Groups", [
        ("G ∈ Group", "all G in Group", "a group", "a set with an operation ·, an identity 1 and inverses", "∀ G ∈ Group, a b ∈ G: a·b·b⁻¹ = a", "all G in Group, a b in G: ", "group operation axioms"),
        ("G ∈ CommGroup", "all G in CommGroup", "an abelian group", "a group where a·b = b·a always", "", "all G in CommGroup, a b in G: ", "abelian commutative group"),
        ("1", "1", "identity element", "1·a = a·1 = a (some books write e)", "a·1 = a", "", "identity neutral unit e"),
        ("a⁻¹", "a^-1", "inverse", "a·a⁻¹ = a⁻¹·a = 1", "(a·b)⁻¹ = b⁻¹·a⁻¹", "", "inverse"),
        ("Subgroup(G)", "Subgroup(G)", "type of subgroups", "use as: all H K in Subgroup(G)", "∀ H K ∈ Subgroup(G): H ⊓ K ≤ H", "Subgroup(G)", "subgroup type"),
        ("H ≤ K", "H <= K", "subgroup of", "every member of H is in K (H ⊆ K works too)", "{1} ≤ H ≤ K ≤ G", "", "subgroup contained inclusion chain"),
        ("{1}", "{1}", "trivial subgroup", "next to subgroups, {1} means the trivial subgroup (Lean writes ⊥)", "{1} ≤ H", "", "trivial bottom"),
        ("⊤", "top", "the whole group or space", "next to subgroups / subspaces; writing G or V there means the same", "H ≤ ⊤", "", "top whole everything"),
        ("⊥", "bot", "trivial subgroup / zero subspace", "the same as {1} (groups) or {0} (spaces)", "⊥ ≤ H", "", "bottom trivial zero"),
        ("H ⊓ K", "H cap K", "intersection of subgroups", "a subgroup again (Lean writes ⊓)", "H ⊓ K ≤ H", "", "intersection meet"),
        ("closure {a}", "closure {a}", "subgroup generated", "the smallest subgroup containing a", "a ∈ closure {a}", "closure ", "generated cyclic span"),
        ("normal H", "normal H", "normal subgroup", "g·h·g⁻¹ ∈ H for all g ∈ G, h ∈ H", "", "normal ", "normal conjugate"),
        ("order(g)", "order(g)", "order of an element", "the smallest n > 0 with gⁿ = 1 (0 if none)", "order(1) = 1", "order(", "order element"),
        ("center(G)", "center(G)", "center", "the elements that commute with everything", "", "center(", "center commute"),
    ]),
    *_n("Linear algebra", [
        ("V ∈ VectorSpace(ℝ)", "all V in VectorSpace(R)", "a vector space over ℝ", "vectors you can add and scale by numbers", "∀ V ∈ VectorSpace(ℝ), u v ∈ V: u + v = v + u", "all V in VectorSpace(R), u v in V: ", "vector space module abstract"),
        ("a·v", "a*v", "scalar times vector", "a number times a vector (Lean writes •)", "a·(u + v) = a·u + a·v", "", "scalar multiplication smul"),
        ("Subspace(V)", "Subspace(V)", "type of subspaces", "use as: all U W in Subspace(V)", "", "Subspace(V)", "subspace type submodule"),
        ("U ≤ W", "U <= W", "subspace of", "every vector of U is in W (U ⊆ W works too)", "{0} ≤ U ≤ V", "", "subspace inclusion chain"),
        ("{0}", "{0}", "zero subspace", "next to subspaces, {0} means the zero subspace (Lean writes ⊥)", "{0} ≤ ker T", "", "zero trivial bottom"),
        ("U ⊓ W", "U cap W", "intersection of subspaces", "a subspace again (Lean writes ⊓)", "U ⊓ W ≤ U", "", "intersection meet"),
        ("U ⊔ W", "U + W", "sum of subspaces", "all u + w; the smallest subspace containing both (Lean writes ⊔)", "U ≤ U ⊔ W", "", "sum join"),
        ("Lin(V, W)", "Lin(V, W)", "linear maps from V to W", "T(u + v) = T(u) + T(v) and T(a·u) = a·T(u)", "∀ T ∈ Lin(V, W): T(0) = 0", "Lin(V, W)", "linear map transformation homomorphism"),
        ("T(v)", "T(v)", "apply a linear map", "", "T(u + v) = T(u) + T(v)", "", "apply evaluate"),
        ("ker T", "ker T", "kernel", "{v | T(v) = 0}, a subspace of V", "{0} ≤ ker T ≤ V", "ker ", "kernel null space"),
        ("im T", "im T", "image", "{T(v) | v ∈ V}, a subspace of W", "im T ≤ W", "im ", "image range column space"),
    ]),
    *_n("Greek letters", [(g, w, w, "a Greek letter (any variable name)", "", "", "greek letter") for w, g in GREEK]),
]


def proof_moves() -> list[Notation]:
    from ..help import VERBS

    return [Notation(word, word, word, meaning, example.splitlines()[0], "Proof moves", "", "verb tactic step")
            for word, (example, meaning, _lean) in VERBS.items()]


def catalog() -> list[Notation]:
    return CATALOG + proof_moves()


CATEGORIES = list(dict.fromkeys(n.category for n in CATALOG)) + ["Proof moves"]


def search(query: str, items: list[Notation] | None = None) -> list[Notation]:
    """Entries matching every word of the query; best matches (exact typed form or symbol) first."""
    items = items if items is not None else catalog()
    q = query.strip().lower()
    if not q:
        return items
    words = q.split()

    def haystack(n: Notation) -> str:
        return f"{n.symbol} {n.typed} {n.name} {n.meaning} {n.keywords} {n.category}".lower()

    hits = [n for n in items if all(w in haystack(n) for w in words)]

    def score(n: Notation) -> int:
        if q in (n.typed.lower(), n.symbol.lower()):
            return 0
        if n.name.lower().startswith(q) or n.typed.lower().startswith(q):
            return 1
        if all(w in n.name.lower() for w in words):
            return 2
        return 3

    return sorted(hits, key=lambda n: (score(n), CATEGORIES.index(n.category) if n.category in CATEGORIES else 99))


# A word that names an entry written with more around it (ker → ker T): what K explains.
WORDS = {
    "ker": "ker T", "im": "im T", "closure": "closure {a}", "normal": "normal H", "order": "order(g)",
    "center": "center(G)", "Mat": "Mat(2, 2, ℝ)", "Set": "Set(ℤ)", "Subgroup": "Subgroup(G)",
    "Subspace": "Subspace(V)", "Lin": "Lin(V, W)", "VectorSpace": "V ∈ VectorSpace(ℝ)", "Group": "G ∈ Group",
    "CommGroup": "G ∈ CommGroup", "gcd": "gcd(a, b)", "lcm": "lcm(a, b)", "max": "max(a, b)",
    "min": "min(a, b)", "abs": "|x|", "floor": "⌊x⌋", "ceil": "⌈x⌉", "choose": "choose(n, k)", "fib": "fib n",
    "factorial": "!", "injective": "f is injective", "surjective": "f is surjective",
    "bijective": "f is bijective", "rank": "rank A", "trace": "trace A", "transpose": "Aᵀ", "ᵀ": "Aᵀ",
    "⁻¹": "A⁻¹", "ᶜ": "Aᶜ", "∖": "A ∖ B", "setminus": "A ∖ B", "∘": "f ∘ g", "circ": "f ∘ g",
    "linearly": "independent", "divides": "∣", "positive": "x is positive", "negative": "x is positive",
    "nonnegative": "x is positive", "nonpositive": "x is positive", "nonzero": "x is positive", "zero": "x is positive",
}


def lookup(symbol_or_word: str) -> Notation | None:
    for n in catalog():
        if symbol_or_word in (n.symbol, n.typed):
            return n
    target = WORDS.get(symbol_or_word)
    return next((n for n in CATALOG if n.symbol == target), None) if target else None
