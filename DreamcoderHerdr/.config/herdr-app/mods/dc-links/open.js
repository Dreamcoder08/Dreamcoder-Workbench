// Pure Neovim target planner for terminal Ctrl+click file links.
const PASS_EXT = /\.(?:png|jpe?g|webp|gif|bmp|ico|svg|pdf|mp4|webm|mov|mp3|wav|zip|tar|gz|xz|zst|7z|wasm)$/i;

export function nvimArgsFor(click) {
  const path = click?.link?.path;
  if (!path || typeof path !== "string") return null;
  if (click?.source?.machine) return null;
  if (PASS_EXT.test(path)) return null;

  const line = Number.isInteger(click.link.line) && click.link.line > 0 ? click.link.line : null;
  const col = Number.isInteger(click.link.column) && click.link.column > 0 ? click.link.column : null;

  if (line && col) return ["nvim", `+call cursor(${line},${col})`, "--", path];
  if (line) return ["nvim", `+${line}`, "--", path];
  return ["nvim", "--", path];
}
