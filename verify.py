"""CPU proof session for LANG-01. Input files are successive revisions."""
from pathlib import Path
import argparse
import json
import subprocess as sp
import tempfile
import time

ROOT = Path(__file__).resolve().parent
Z3 = ROOT / '.venv/bin/z3'
LEAN = ROOT / '.tools/lean-4.19.0-linux/bin/lean'
RESET = b'(reset)\n'


def run(args, cwd, data=b''):
    return sp.run(args, cwd=cwd, input=data, capture_output=True, timeout=45)


class Session:
    """One fixed toolchain, no shared or on-disk cache of proof verdicts."""
    def __init__(self, compiler):
        self.compiler = compiler.resolve()
        self.proved = set()
        self.lean = set()

    def check(self, source, full=False, whole=False):
        start = time.perf_counter_ns()
        stats = dict(z3_calls=0, hits=0, goals=0, lean='skipped')

        def finish(result, diagnostic=''):
            return dict(stats, result=result, diagnostic=diagnostic,
                        ms=round((time.perf_counter_ns()-start)/1e6, 3))

        with tempfile.TemporaryDirectory() as directory:
            cwd = Path(directory)
            args = [self.compiler] if full or whole else [self.compiler, '--obligations']
            build = run(args, cwd, source)
            if build.returncode:
                if build.returncode != 1:
                    raise RuntimeError(build.stderr)
                return finish('compile-error', build.stderr.decode(errors='replace').strip())
            if full or whole:
                goals = [(cwd/'check.smt2').read_bytes()]
            else:
                parts = build.stdout.split(RESET)
                if parts.pop() or not parts or any(not g.endswith(b'(check-sat)\n') for g in parts):
                    raise ValueError('malformed obligation stream')
                goals = parts
            pending = [g for g in goals if full or g not in self.proved]
            stats.update(goals=len(goals), hits=len(goals)-len(pending))
            if pending:
                stats['z3_calls'] = 1
                proc = run([Z3, '-in'], cwd, RESET.join(pending))
                answers = proc.stdout.splitlines()
                if (proc.returncode or len(answers) != len(pending)
                        or set(answers) - {b'sat', b'unsat'}):
                    raise RuntimeError((proc.stdout, proc.stderr))
                if b'sat' in answers:
                    return finish('counterexample')
            proof = (cwd/'Loss.lean').read_bytes()
            if full or proof not in self.lean:
                stats['lean'] = 'ran'
                proc = run([LEAN, 'Loss.lean'], cwd)
                if proc.returncode or b'sorry' in proc.stdout + proc.stderr:
                    raise RuntimeError((proc.stdout, proc.stderr))
            else:
                stats['lean'] = 'hit'
            if not full:
                self.proved.update(pending)
                self.lean.add(proof)
            return finish('verified')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--full', action='store_true')
    parser.add_argument('files', type=Path, nargs='+')
    opts = parser.parse_args()
    session = Session(ROOT/'LANG-01/build/aya')
    failed = False
    for path in opts.files:
        record = session.check(path.read_bytes(), opts.full)
        print(json.dumps(dict(record, file=str(path))))
        failed |= record['result'] != 'verified'
    raise SystemExit(int(failed))
