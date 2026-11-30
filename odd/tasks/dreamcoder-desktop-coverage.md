# Dreamcoder desktop coverage

Objective: every visible ML4W/Hyprland desktop surface follows Dreamcoder Dark and Light from `tokens.json`; Matugen writes nothing visible.
Branches: one `fix/`/`feat/` branch and PR per surface off `main`. Delivery: merge commit after green CI. Runners: pytest (`.venv`), bats (`tests/shell`, `tests/ml4w`).

## Specs

- S1. "todo debe estar en la vanguardia con el system desing dreamcoder dark , dreamcoder light y mas": each surface below uses Dreamcoder tokens in both modes, verified by a test and, where it renders, a screenshot measurement in the live mode.
- S2. Hyprland colours in Light load the current Lúcuma palette, not the stale `~/.config/hypr/hypr-colors-light.lua` (`f3eadc`).
- S3. swaync notifications and control centre: no hardcoded upstream colours that ignore the mode (music player text `alpha(#000000,0.8)`, `#FFFFFF` borders, `alpha(black,0.6)` backgrounds, undefined `@crust`/`@hover`).
- S4. ALT+Tab app switcher: panel, text and borders follow the mode (today hardcoded dark; only the accent follows `primary`).
- S5. hyprtoolkit dialogs (`~/.config/hypr/hyprtoolkit.conf`) use Dreamcoder colours; its Matugen template is disabled.
- S6. GTK3/4 in Light use Dreamcoder Lúcuma (PR #105).
- S7. Qt (qt6ct) in Light uses a Dreamcoder Light palette.
- S8. Rofi variant configs use `@on-surface` instead of hardcoded `#FFFFFF` window text.
- S9. Matugen templates whose outputs nothing visible reads (kitty, btop, pywalfox, sequences, walker, ohmyposh) are disabled, removing their side-effect post hooks.
- S10. Zen and Obsidian get the Dreamcoder CSS the repo already generates (install step), if it can be done without touching private browser data beyond the theme file.
- Out of scope: Chrome, VS Code, SDDM (no repo hook or root needed); give manual steps instead.

## Tasks

| ID | Specs | Route | Status | Evidence |
|---|---|---|---|---|
| T1 | S2 | inline | done | PR #106 (78bdc6d): sync writes dreamcoder-colors.lua; live file now a regular file equal to colors.lua |
| T2 | S6 | inline | done | PR #105 (1938ab6) |
| T3 | S3 | inline | done | PR #107 (4086345); live notification body 11.5:1, no parse errors from dreamcoder.css |
| T4 | S4 | inline | done | PR #109 (72928d4); measured text 5.4-16.8:1 Dark and Light |
| T5 | S5 | inline | done | PR #111 (b58980a), replaces #108 (commitlint body length) |
| T6 | S7 | inline | done | PR #110 (e725e9c) |
| T7 | S8 | inline | done, no change | window `color` has no visible effect: #FFFFFF vs #FF0000 renders pixel-identical |
| T8 | S9 | inline | done | PR #115 (ab7d39e); live: only gtk3, gtk4, walker remain enabled |
| T9 | S10 | inline | done | PR #114 (d2a157c, d4bfd2b); installed in 6 Zen profiles and 1 vault with *.dreamcoder-backup; Zen frame measured #000000 Dark / #f9f6f2 Light on a throwaway profile |
| T10 | S1 | inline | done | PR #113 (a49cfc7): btop live theme showed July palette; now #000000/#E6E6E6/#A5B4FC |
| T11 | S1 | inline | done | PR #112 (11ebece): 8 orphan unsuffixed theme copies removed; dunst flip + doctor btop repair repointed |

## Log

- L1 (2026-11-29, user): "espera pero porque estamos por partes se supone que todo debe estar en la vanguardia con el system desing dreamcoder dark , dreamcoder light y mas"
- L2 (2026-11-29, user, approving the inventory plan): "perfect autorizo todo and continue"
- L3: Inventory (read-only explorer) found the gaps in S2-S10; S2 spot-checked: live `hypr-colors-light.lua` starts `f3eadc`, repo copy starts `f9f6f2`.
- L4: T7 needs no change (pixel-identical render with the literal replaced). Walker's matugen template stays enabled in T8 so walker keeps current colours if the launcher is switched to it; a Dreamcoder walker renderer is a follow-up.
- L5: My errors: a `#` comment leaked into rofi colors.rasi (fixed, guarded by test); a commit body over 100 chars failed commitlint on #108 (redone as #111 instead of force-pushing).
- L6 (2026-11-30, user, on Zen/Obsidian after being told both have deliberate per-profile/vault customisation): chose "Dreamcoder completo".
- L7: Zen sets its workspace gradient inline on #zen-browser-background/#zen-toolbar-background (ZenGradientGenerator.mjs); variable overrides alone left the sidebar #131313, a direct !important background fixed it. Zen accent is set inline on :root and loses to !important.
- L8 (close): all S1-S10 covered. Out of scope with manual steps: Chrome (Settings → Appearance → custom colour #A5B4FC), VS Code (no repo target), SDDM (root-owned theme). Follow-ups: Dreamcoder renderer for walker (only visible if the launcher is switched to walker); ML4W swaync glass theme has unitless box-shadow upstream.
- L9 (2026-11-30, user: "yes continue" to theming SDDM once passwordless sudo was found): SDDM moved in scope; `scripts/install-sddm-theme.sh` installs a Dreamcoder greeter on the sddm-astronaut-theme QML, verified with `sddm-greeter-qt6 --test-mode` screenshots in Dark and Light. The swaync glass box-shadow follow-up needs no change: `dreamcoder.css` redeclares those shadows.
- L10 (2026-11-30, user: "te autorizo todo and continue" to Chrome): Chrome moved in scope. The BrowserThemeColor policy was tried and dropped: measured frame #A5B4FC and a light page (224,230,254) with the system in Dark; without it the page was black. Per-profile `user_color2` keeps dark mode (page (31,41,52)). `scripts/install-chrome-theme.sh` seeds the 3 profiles; previous colour was #FFA100, kept in Preferences.dreamcoder-backup. A copied profile resets its theme even with the original prefs (control run), so the real-profile check is the user's next Chrome start.
