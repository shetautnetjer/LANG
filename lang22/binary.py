"""A local, synthetic ELF contrast. No external source or downloaded binary."""
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from .capture import digest, require


def demo():
    with TemporaryDirectory() as tmp:
        root = Path(tmp)

        def run(*args):
            return subprocess.check_output(args, cwd=root, timeout=20)

        (root/"probe.cpp").write_text(
            '#include "values.h"\nextern "C" int puts(const char*);\n'
            'int main() { puts(LABEL); return VALUE == 42 ? 0 : 1; }\n')
        rows = []
        for value, label in (("42", "A"), ("(6*7)", "A"), ("42", "B")):
            (root/"values.h").write_text(f'#define VALUE {value}\n#define LABEL "{label}"\n')
            pp = run("g++", "-E", "-P", "probe.cpp")
            run("g++", "-std=c++20", "-O2", "-Wl,--build-id=none", "probe.cpp", "-o", "probe")
            run("objcopy", "--dump-section", ".text=text.bin", "probe", "copy")
            result = run("./probe")
            require(result == (label+"\n").encode(), "wrong local output")
            rows.append(dict(pp=digest(pp), text=digest((root/"text.bin").read_bytes()),
                             elf=digest((root/"probe").read_bytes()), output=label))
        require(rows[0]["elf"] != rows[2]["elf"], "expected different artifacts")
        return rows


if __name__ == "__main__":
    for row in demo():
        print(row)
