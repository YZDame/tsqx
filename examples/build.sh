#!/bin/sh
# Build from the checkout, leaving the archived ASY and PDF figures intact.
set -eu
cd "$(dirname "$0")"
root=$(pwd)
export PYTHONPATH="$root/..${PYTHONPATH:+:$PYTHONPATH}"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
cp tsqx_example.tex .latexmkrc "$stage/"
mkdir "$stage/figures"
cp figures/*.tsqx figures/.tsqxrc.json figures/demo.txt "$stage/figures/"
cd "$stage/figures"

render() {
    src=$1
    name=$2
    shift 2
    python3 -c 'from tsqx.__main__ import main; main()' --v2 -p "$@" "$src" > "$name.asy"
    asy -f pdf "$name.asy"
    test -s "$name.pdf"
}
for src in fig*.tsqx; do
    render "$src" "${src%.tsqx}" -s 7.5cm
done
render demo.txt demo -s 5.5cm
render reflection.tsqx reflection -s 7.5cm
for theme in okabe-ito latte tol-muted matlab colormath print; do
    render theme_demo.tsqx "theme_demo_$theme" --theme "$theme" -s 5.5cm
done

cd "$stage"
latexmk -pdfxe tsqx_example.tex
test -s tsqx_example.pdf
cp tsqx_example.pdf "$root/"
