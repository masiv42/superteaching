"""Runs submitted Java code without network, other programs, or access to the home folder (macOS sandbox-exec)."""
import functools
import os
import pwd
import re
import secrets
import shutil
import subprocess
import tempfile

IMPORTS = "import java.util.*; import java.util.function.*; import java.util.stream.*; import java.math.*;\n"
# Collects everything the test prints and reports its last line with a secret mark, so submitted code cannot simply print a result.
# The mark arrives on stdin and is consumed before any submitted class loads. This stops accidents and easy tricks,
# not an attacker who tampers with the running JVM through reflection.
HARNESS = """public class {name} {{ public static void main(String[] a) throws Throwable {{
 java.util.Scanner in = new java.util.Scanner(System.in); String mark = in.nextLine(); System.setIn(new java.io.ByteArrayInputStream(new byte[0]));
 java.io.PrintStream real = System.out; java.io.ByteArrayOutputStream all = new java.io.ByteArrayOutputStream();
 System.setOut(new java.io.PrintStream(all, true, "UTF-8")); {test}.main(a);
 String[] lines = all.toString("UTF-8").strip().split("\\n"); real.println(mark + " " + lines[lines.length - 1]); real.flush(); System.exit(0); }} }}"""
RULE = """(version 1)(allow default)(deny network*)(deny appleevent-send)(deny lsopen)(deny job-creation)(deny mach-lookup)
(deny signal)(allow signal (target self))(deny process-info*)(allow process-info* (target self))
(deny file-map-executable (subpath "{tmp}"))(deny process-exec*)(allow process-exec* (literal "{java}"))
(deny file-write*)(allow file-write* (subpath "{tmp}") (literal "/dev/null"))
(deny file-read* file-write* file-ioctl (regex #"^/dev/tty"))
(deny file-read-data {private})(allow file-read-data (subpath "{tmp}") (subpath "{jdk}"))"""


@functools.lru_cache(maxsize=None)
def available():
    """macOS has a javac and java even without a JDK. They only print a hint, so ask for the version."""
    if not all(map(shutil.which, ("sandbox-exec", "javac", "java"))):
        return False
    try:
        r = subprocess.run(["javac", "-version"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return False
    version = re.search(r"javac (\d+)", r.stdout + r.stderr)
    return r.returncode == 0 and bool(version) and int(version[1]) >= 17


def run_java(classes, test_file):
    """Compile the classes with one test program. Returns (share of passed checks, message), None if not graded."""
    if not available():
        return None, "not graded: needs macOS sandbox-exec and a JDK 17 or newer"
    tmp = os.path.realpath(tempfile.mkdtemp())
    try:
        env = {"PATH": os.environ["PATH"], "HOME": tmp, "LANG": "de_DE.UTF-8"}
        run = lambda cmd, seconds, text="": subprocess.run(cmd, input=text, capture_output=True, text=True, env=env, cwd=tmp, timeout=seconds)
        files = []
        for name, code in classes.items():
            if re.match(r"(?i)main$|.*test", name) or not re.fullmatch(r"\w+", name):
                continue
            code = re.sub(r"(^|\n)((?:abstract |final )*(?:class|interface|enum|record) %s\b)" % name, r"\1public \2", code, count=1)
            files.append("%s/%s.java" % (tmp, name))
            with open(files[-1], "w", encoding="utf-8") as f:
                f.write(IMPORTS + code)
        name, mark = os.path.splitext(os.path.basename(test_file))[0], secrets.token_hex(12)
        harness = "Harness" + secrets.token_hex(6)
        files.append("%s/%s.java" % (tmp, harness))
        with open(files[-1], "w", encoding="utf-8") as f:
            f.write(HARNESS.format(name=harness, test=name))
        os.mkdir(tmp + "/out")
        r = run(["javac", "-proc:none", "-cp", tmp + "/out", "-sourcepath", tmp + "/out", "-processorpath", tmp + "/out", "-encoding", "UTF-8", "-d", tmp + "/out"] + files + [test_file], 90)
        if r.returncode:
            return 0.0, "does not compile: " + r.stderr[:300]
        jdk = os.path.realpath(re.search(r"java\.home = (.+)", run(["java", "-XshowSettings:properties", "-version"], 30).stderr)[1].strip())
        homes = sorted({os.path.realpath(os.path.expanduser("~")), pwd.getpwuid(os.getuid()).pw_dir, "/Users", "/Volumes"})
        rule = RULE.format(tmp=tmp, java=jdk + "/bin/java", jdk=jdk, private=" ".join('(subpath "%s")' % h for h in homes))
        try:
            r = run(["sandbox-exec", "-p", rule, jdk + "/bin/java", "-XX:-UsePerfData", "-Djava.awt.headless=true", "-cp", tmp + "/out", harness], 25, mark + "\n")
        except subprocess.TimeoutExpired:
            return 0.0, "endless loop"
        m = re.fullmatch(mark + r" (\d+)/([1-9]\d*)\b(.*)", r.stdout.strip(), re.S)
        return (min(1.0, int(m[1]) / int(m[2])), ("%s/%s%s" % (m[1], m[2], m[3]))[:300]) if m else (0.0, (r.stdout + r.stderr)[:300])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
