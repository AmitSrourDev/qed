#!/usr/bin/env node
// qed is a Python program; this runs the PyPI package of the same version through uv or pipx.
const { spawnSync } = require("child_process");
const fs = require("fs");
const path = require("path");
const { version } = require("../package.json");

const pkg = `qed-lean==${version}`;
const args = process.argv.slice(2);
const runners = [
  ["uvx", ["--from", pkg, "qed", ...args]],
  ["pipx", ["run", "--spec", pkg, "qed", ...args]],
];

// uv and pipx would find this shim as `qed` on the PATH and warn about it: hide its folder from them
const me = fs.realpathSync(__filename);
const isMe = (dir) => {
  try {
    return fs.realpathSync(path.join(dir, "qed")) === me;
  } catch {
    return false;
  }
};
const PATH = (process.env.PATH || "").split(path.delimiter).filter((dir) => !isMe(dir)).join(path.delimiter);
const env = { ...process.env, PATH };

for (const [cmd, argv] of runners) {
  const r = spawnSync(cmd, argv, { stdio: "inherit", env });
  if (r.error && r.error.code === "ENOENT") continue;
  process.exit(r.status ?? 1);
}
console.error(`qed runs on Python. Install it with one of:
  uv tool install qed-lean      (https://docs.astral.sh/uv/)
  pipx install qed-lean
  brew install qed-lean/tap/qed
then run:  qed setup`);
process.exit(1);
