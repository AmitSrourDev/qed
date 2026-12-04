#!/usr/bin/env node
// qed is a Python program; this runs the PyPI package of the same version through uv or pipx.
const { spawnSync } = require("child_process");
const { version } = require("../package.json");

const pkg = `qed-lean==${version}`;
const args = process.argv.slice(2);
const runners = [
  ["uvx", ["--from", pkg, "qed", ...args]],
  ["pipx", ["run", "--spec", pkg, "qed", ...args]],
];

for (const [cmd, argv] of runners) {
  const r = spawnSync(cmd, argv, { stdio: "inherit" });
  if (r.error && r.error.code === "ENOENT") continue;
  process.exit(r.status ?? 1);
}
console.error(`qed runs on Python. Install it with one of:
  uv tool install qed-lean      (https://docs.astral.sh/uv/)
  pipx install qed-lean
  brew install AmitSrourDev/tap/qed
then run:  qed setup`);
process.exit(1);
