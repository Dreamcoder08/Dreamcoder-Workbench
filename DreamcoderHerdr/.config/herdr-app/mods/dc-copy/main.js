// Vim copy mode for Herdr terminals: navigate scrollback and yank text without
// touching the mouse. Opened via `ctrl-shift-space` or the command palette.
import { View, div } from "gpui-kit";
import { h_flex, v_flex } from "gpui-base";
import { checking, closeOverlay, focused, notify, props, run, terminals, theme } from "herdr";
import { copyActionFor } from "./keys.js";

export default class CopyMode extends View {
  init(_props, cx) {
    this.handle = cx.focus_handle();
    this.terminal = focused()?.terminal ?? null;
    this.mode = "move";
    this.handle.focus();
    if (checking()) return;
    if (!this.terminal) {
      notify({ title: "Copy mode: no focused terminal", level: "warning", timeout: 2000 });
      this.dismiss();
      return;
    }
    run("terminal.select", { terminal: this.terminal, at: "cursor", mode: "cell" });
  }

  dismiss() {
    closeOverlay(props()?.overlay);
  }

  selection() {
    if (!this.terminal) return null;
    return terminals().find((t) => t.address === this.terminal)?.selection ?? null;
  }

  handleKey(e, cx) {
    const action = copyActionFor(e, this.mode);
    if (!action || !this.terminal) return;
    cx.stop_propagation();

    if (action.kind === "cancel") {
      run("terminal.clear_selection", { terminal: this.terminal });
      this.dismiss();
      return;
    }
    if (action.kind === "yank") {
      run("terminal.copy", { terminal: this.terminal });
      run("terminal.clear_selection", { terminal: this.terminal });
      notify({ title: "Copied selection", level: "info", timeout: 1500 });
      this.dismiss();
      return;
    }
    if (action.kind === "word") {
      const end = this.selection()?.end ?? "cursor";
      this.mode = "visual";
      run("terminal.select", { terminal: this.terminal, at: end, mode: "word" });
      cx.notify();
      return;
    }
    if (action.kind === "mode") {
      const end = this.selection()?.end ?? "cursor";
      this.mode = action.mode;
      run("terminal.select", {
        terminal: this.terminal,
        at: end,
        mode: action.mode === "line" ? "line" : "cell",
      });
      cx.notify();
      return;
    }
    if (action.kind === "move") {
      run("terminal.adjust_selection", { terminal: this.terminal, direction: action.direction });
      if (this.mode === "move") {
        // Collapse anchor onto the moving end so MOVE behaves like a Vim cursor.
        cx.timer.after(16, (cx) => {
          if (this.mode !== "move") return;
          const end = this.selection()?.end;
          if (end) run("terminal.select", { terminal: this.terminal, at: end, mode: "cell" });
          cx.notify();
        });
      }
      cx.notify();
    }
  }

  render() {
    const t = theme();
    const sel = this.selection();
    const badgeColor = this.mode === "move" ? t.muted : t.accent;
    const badgeBg = this.mode === "move" ? t.raised : t.selected;
    const label = { move: "COPY", visual: "VISUAL", line: "V-LINE" }[this.mode];
    const pos = sel ? `row ${sel.end.row} col ${sel.end.col}` : "cursor";

    return v_flex()
      .id("dc-copy")
      .track_focus(this.handle)
      .on_key_down((e, cx) => this.handleKey(e, cx))
      .w_full()
      .px(14)
      .py(10)
      .gap(6)
      .bg(t.popover)
      .text_color(t.foreground)
      .child(
        h_flex()
          .gap(10)
          .items_center()
          .child(
            div()
              .px(7)
              .py(2)
              .rounded(5)
              .bg(badgeBg)
              .text_color(badgeColor)
              .text_size(11)
              .font_semibold()
              .child(label),
          )
          .child(div().flex_1().text_size(12).text_color(t.muted).child("h j k l · ctrl-u/d · g/G · 0/$ · v/V/w · y yank · Esc"))
          .child(div().text_size(11).text_color(t.dim).child(pos)),
      );
  }
}
