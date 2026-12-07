import assert from "node:assert/strict";
import test from "node:test";
import { nvimArgsFor } from "../../DreamcoderHerdr/.config/herdr-app/mods/dc-links/open.js";

test("opens plain local file in Neovim with end-of-options separator", () => {
  assert.deepEqual(
    nvimArgsFor({ link: { path: "/tmp/app.py" }, source: { machine: null } }),
    ["nvim", "--", "/tmp/app.py"],
  );
});

test("opens local file at exact line number", () => {
  assert.deepEqual(
    nvimArgsFor({ link: { path: "/tmp/app.py", line: 42 }, source: {} }),
    ["nvim", "+42", "--", "/tmp/app.py"],
  );
});

test("opens local file at exact line and column", () => {
  assert.deepEqual(
    nvimArgsFor({ link: { path: "/tmp/app.py", line: 42, column: 7 }, source: {} }),
    ["nvim", "+call cursor(42,7)", "--", "/tmp/app.py"],
  );
});

test("ignores column when line is absent", () => {
  assert.deepEqual(
    nvimArgsFor({ link: { path: "/tmp/app.py", column: 7 }, source: {} }),
    ["nvim", "--", "/tmp/app.py"],
  );
});

test("passes media, binary, remote, and unresolved paths through", () => {
  assert.equal(nvimArgsFor({ link: { path: "/tmp/shot.PNG" }, source: {} }), null);
  assert.equal(nvimArgsFor({ link: { path: "/tmp/spec.pdf" }, source: {} }), null);
  assert.equal(nvimArgsFor({ link: { path: "/tmp/app.py" }, source: { machine: "devbox" } }), null);
  assert.equal(nvimArgsFor({ link: { path: null, line: 5 }, source: {} }), null);
});
