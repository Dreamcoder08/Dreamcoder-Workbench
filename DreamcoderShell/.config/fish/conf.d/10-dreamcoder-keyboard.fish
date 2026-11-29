# Dreamcoder terminal editing ergonomics (fish 4 key notation).
# Legacy escapes are reinterpreted by fish 4: `bind \x7f` binds the Delete
# key, not Backspace. Only the overrides of fish's defaults live here; ctrl-l
# keeps fish 4.1's default, which pushes the screen into scrollback.
if status is-interactive
    bind backspace backward-delete-char
    bind ctrl-h backward-delete-char
    bind delete delete-char
    bind ctrl-left backward-word
    bind ctrl-right forward-word
    bind alt-backspace backward-kill-word
    bind ctrl-backspace backward-kill-word
    bind ctrl-w backward-kill-word
    bind ctrl-u backward-kill-line
    bind ctrl-k kill-line
    bind home beginning-of-line
    bind end end-of-line
    bind ctrl-home beginning-of-line
    bind ctrl-end end-of-line
end
