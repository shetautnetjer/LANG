# LANG-01 | Immutable replay kernel
Aya research prototype, 21 December 2026. Owner Aya. Reviewer Khamani.
Standalone experiment inspired by BSL-07. No changes to the SDK or harness.

Run ./run.sh from this directory with Bash, g++ (C++20) and z3 on PATH.
The script rebuilds the outputs under build/ and tests the positive and negative cases.
Read replay.aya first. The language has exactly three inputs and one contract.
Each line binds a fresh name once or returns a previously defined integer.
add/sub take two integers. pick h a b returns a if prediction h is true, b otherwise.
No mutation, recursion, loops, allocation or I/O in the expression language.
The compiler uses a single indexed expression table. Native execution has no parser or interpreter.

For each bin p,n count positive and negative events. Require p,n >= 0 and p+n <= 32767.
Callers must validate these preconditions. Alien represents false/true as 0/1.
The output is twice the misclassification count. Sum with a sufficiently wide accumulator and divide by two.
The supplied program uses signed differences to demonstrate the BSL identity.
Direct selection is simpler for this specific task and should be a performance baseline.

## Evidence and limitations
- Z3 checks whether any in-domain inputs violate the fixed target or overflow any signed 32-bit intermediate in the integer encoding. Only unsat passes. This does not verify the compiler or binary.
- CPU tests independently count raw mismatches in 10,000 synthetic 512-event histories over 256 bins. No original BSL archives used.
- original-results.txt records one run. Hot-array throughput repeatedly reads the same small arrays. Compiler optimizations apply. No end-to-end performance advantage established.
- build/Loss.lean is a candidate integer proof. Try lean build/Loss.lean with Lean 4. Cloud check.sh now tests the proof and a negative control.
- gpu.cu shares the generated header. Try nvcc -std=c++17 -Ibuild -c gpu.cu. Kernel only. No launch, allocation, device check or GPU timing here.
- build/loss.aln is experimental Alien source. reference.rt is a separate Rattle oracle sketch, not a linked verifier. Neither has been compiled. No proof transfers automatically between targets.
- Next step: run the exact same vectors through each external target, compare every output, then benchmark against hand-written selection including GPU transfers. Keep failed checks visible.
References: https://github.com/alienlang/alien and https://github.com/anthropics/rattle
