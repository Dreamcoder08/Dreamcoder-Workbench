# Yazi shell wrapper: changes the shell's working directory on exit.
# https://yazi-rs.github.io/docs/quick-start/#shell-wrapper
function y --description "Launch yazi and cd to its last directory on exit"
    set -l tmp (mktemp -t "yazi-cwd.XXXXXX")
    yazi $argv --cwd-file="$tmp"
    if set -l cwd (command cat -- "$tmp"); and test -n "$cwd"; and test "$cwd" != "$PWD"
        builtin cd -- "$cwd"
    end
    rm -f -- "$tmp"
end
