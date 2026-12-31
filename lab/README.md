# 浏览器渲染试验

在项目根目录执行 bash lab/probe.sh /path/to/tsqx-compiler，打开 http://127.0.0.1:8573/ 。只运行固定的随书样例，临时目录独立于站点。Compiler 使用 ae34cd117cc05a509aab55664f70410e3613e58c。

- esbuild 仅打包 evaluateTsqxNative 与 renderNativeSvg 及所需模块，约 41.7 KiB。一次本机 Chromium 冷加载约 113 ms。Okabe–Ito 下例 1–4、6、7 输出 SVG，无失败断言，但未提供 TexGlyphCache，均报告 missingLabels。例 5 缺 point，例 8 缺自定义函数。不能当作完整排印结果。
- [Asymptote-web](https://github.com/Julieisbaka/Asymptote-web) 0.3.3 的 dist 约 34 MiB，WASM 约 32 MiB，单次本机初始化约 902 ms。单位圆、下标标签和 geometry 最小样例生成 SVG，未证明字形与 TeX 相同。含 ldgeo 的归档例 1、4 在 tex=none 时因 usepackage 失败。计时为回环网络单次观察，非生产基准。
- 等共享核心稳定后，在独立 Worker 内仅启用受支持的 TS 子集，限制输入、时间和内存，超时销毁，使用受限图片容器展示 SVG。缺字或不支持时明确提示并保留原图。正式输出使用上游 CLI、主题脚本、本地 Asymptote 与 TeX。不要自动运行任意原生代码。
- [HTTP Server](https://github.com/vectorgraphics/asymptote-http-server) 接收源码调用命令行。本试验不向公共端点发送数据。服务端方案须先具备每任务隔离、禁网、只读基础镜像、临时文件清理、资源上限与输出验证。
