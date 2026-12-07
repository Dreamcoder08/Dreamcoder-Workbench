// Pure Vim keymap for dc-copy (Herdr terminal copy mode).
const DIRECTIONS = {
  h: "left",
  left: "left",
  j: "down",
  down: "down",
  k: "up",
  up: "up",
  l: "right",
  right: "right",
  "0": "line_start",
  "^": "line_start",
  home: "line_start",
  "$": "line_end",
  end: "line_end",
  pageup: "page_up",
  pagedown: "page_down",
};

export function copyActionFor(event, mode = "move") {
  const raw = event?.key;
  if (!raw || typeof raw !== "string") return null;
  const ctrl = Boolean(event?.modifiers?.control);
  const shift = Boolean(event?.modifiers?.shift);
  const key = raw.toLowerCase();

  if (key === "escape" || key === "q") return { kind: "cancel" };
  if (key === "y" || key === "enter") return { kind: "yank" };
  if (ctrl && key === "u") return { kind: "move", direction: "page_up" };
  if (ctrl && key === "d") return { kind: "move", direction: "page_down" };
  if (key === "g") return { kind: "move", direction: shift || raw === "G" ? "end" : "home" };
  if (key === "v") {
    const target = shift || raw === "V" ? "line" : "visual";
    return { kind: "mode", mode: mode === target ? "move" : target };
  }
  if (key === "w") return { kind: "word" };
  if (key in DIRECTIONS) return { kind: "move", direction: DIRECTIONS[key] };
  return null;
}
