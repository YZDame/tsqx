import geometry;
size(5.5cm);
usepackage("amsmath");
usepackage("amssymb");
settings.tex="pdflatex";
settings.outformat="pdf";

pair A = dir(110);
pair B = dir(210);
pair C = dir(330);
pair O = circumcenter(A, B, C);

filldraw(A--B--C--cycle, opacity(0.1)+lightcyan, blue);
filldraw(circumcircle(A, B, C), opacity(0.15)+lightyellow, red);

dot("$A$", A, dir(A));
dot("$B$", B, dir(B));
dot("$C$", C, dir(C));
dot("$O$", O, dir(O));

/* --------------------------------+
| TSQX: by Evan Chen and CJ Quines |
| https://github.com/vEnhance/tsqx |
+----------------------------------+
# 用 .txt 也完全可以！
A = dir 110
B = dir 210
C = dir 330
O = circumcenter A B C

A--B--C--cycle / 0.1 lightcyan / blue
circumcircle A B C / 0.15 lightyellow / red
*/
