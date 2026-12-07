import assert from "node:assert/strict";
import test from "node:test";
import { copyActionFor } from "../../DreamcoderHerdr/.config/herdr-app/mods/dc-copy/keys.js";

test("maps Vim navigation keys and arrows to terminal directions", () => {
  assert.deepEqual(copyActionFor({ key: "h" }), { kind: "move", direction: "left" });
  assert.deepEqual(copyActionFor({ key: "j" }), { kind: "move", direction: "down" });
  assert.deepEqual(copyActionFor({ key: "k" }), { kind: "move", direction: "up" });
  assert.deepEqual(copyActionFor({ key: "l" }), { kind: "move", direction: "right" });
  assert.deepEqual(copyActionFor({ key: "0" }), { kind: "move", direction: "line_start" });
  assert.deepEqual(copyActionFor({ key: "$" }), { kind: "move", direction: "line_end" });
});

test("maps page and buffer jump keys", () => {
  assert.deepEqual(copyActionFor({ key: "u", modifiers: { control: true } }), { kind: "move", direction: "page_up" });
  assert.deepEqual(copyActionFor({ key: "d", modifiers: { control: true } }), { kind: "move", direction: "page_down" });
  assert.deepEqual(copyActionFor({ key: "g" }), { kind: "move", direction: "home" });
  assert.deepEqual(copyActionFor({ key: "G", modifiers: { shift: true } }), { kind: "move", direction: "end" });
});

test("toggles visual and line selection modes", () => {
  assert.deepEqual(copyActionFor({ key: "v" }, "move"), { kind: "mode", mode: "visual" });
  assert.deepEqual(copyActionFor({ key: "v" }, "visual"), { kind: "mode", mode: "move" });
  assert.deepEqual(copyActionFor({ key: "V", modifiers: { shift: true } }, "move"), { kind: "mode", mode: "line" });
  assert.deepEqual(copyActionFor({ key: "w" }, "move"), { kind: "word" });
});

test("maps yank and cancel keys", () => {
  assert.deepEqual(copyActionFor({ key: "y" }), { kind: "yank" });
  assert.deepEqual(copyActionFor({ key: "enter" }), { kind: "yank" });
  assert.deepEqual(copyActionFor({ key: "escape" }), { kind: "cancel" });
  assert.deepEqual(copyActionFor({ key: "q" }), { kind: "cancel" });
  assert.equal(copyActionFor({ key: "z" }), null);
});
