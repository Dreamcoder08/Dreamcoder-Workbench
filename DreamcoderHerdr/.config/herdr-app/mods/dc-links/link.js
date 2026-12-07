// Terminal Ctrl+click handler: opens local code/text file paths in Neovim
// right beside the clicked pane at the exact line and column. Media/binary
// files and remote paths return "pass" so Herdr's native opener handles them.
import { run } from "herdr";
import { nvimArgsFor } from "./open.js";

export function handleLink(click) {
  const argv = nvimArgsFor(click);
  if (!argv) return "pass";
  const args = { direction: "right", argv };
  if (click?.source?.pane) args.pane = click.source.pane;
  run("pane.split", args);
  return "handled";
}
