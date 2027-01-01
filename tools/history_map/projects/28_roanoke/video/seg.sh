for i in 0 1 2 3; do node render.js seg $i 4 > seg$i.log 2>&1 & done; wait; tail -qn1 seg?.log
