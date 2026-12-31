#!/bin/bash
set -eu
compiler=$(realpath "$1")
out=$(mktemp -d)
echo "$out"
cp book/examples/figures/fig*.{tsqx,asy} "$out/"
echo "import {evaluateTsqxNative,renderNativeSvg} from '$compiler/src/nativeEngine'; self.run=s=>{const r=evaluateTsqxNative(s,{theme:'okabe-ito'}); if(!r.scene)return r; const {svg,missingLabels}=renderNativeSvg(r.scene);return [svg.length,missingLabels,r.assertions]}" | node_modules/.bin/esbuild --bundle --platform=browser --minify --outfile="$out/native.js"
cp lab/index.html "$out/"
npm install --ignore-scripts --prefix "$out" asymptote-web@0.3.3
python3 -m http.server 8573 --bind 127.0.0.1 --directory "$out"
