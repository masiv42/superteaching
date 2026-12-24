"""Runs submitted Java code without network, other programs, or access to the home folder (macOS sandbox-exec)."""
import os
import pwd
import re
import shutil
import subprocess
import tempfile

IMPORTS = "import java.util.*; import java.util.function.*; import java.util.stream.*; import java.math.*;\n"
RULE = """(version 1)(allow default)(deny network*)(deny appleevent-send)(deny lsopen)(deny job-creation)(deny mach-lookup)
(deny signal)(allow signal (target self))(deny process-info*)(allow process-info* (target self))
(deny file-map-executable (subpath "{tmp}"))(deny process-exec*)(allow process-exec* (literal "{java}"))
(deny file-write*)(allow file-write* (subpath "{tmp}") (literal "/dev/null"))
(deny file-read* file-write* file-ioctl (regex #"^/dev/tty"))
(deny file-read-data {private})(allow file-read-data (subpath "{tmp}") (subpath "{jdk}"))"""


def available():
    return bool(shutil.which("sandbox-exec") and shutil.which("javac") and shutil.which("java"))


def run_java(classes, test_file):
    """Compile the classes with one test program. Returns (share of passed checks, message), None if not graded."""
    if not available():
        return None, "not graded: needs macOS sandbox-exec and a JDK"
    tmp = os.path.realpath(tempfile.mkdtemp())
    try:
        env = {"PATH": os.environ["PATH"], "HOME": tmp, "LANG": "de_DE.UTF-8"}
        run = lambda cmd, seconds: subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=tmp, timeout=seconds)
        files = []
        for name, code in classes.items():
            if re.match(r"(?i)main$|.*test", name) or not re.fullmatch(r"\w+", name):
                continue
            code = re.sub(r"(^|\n)((?:abstract |final )*(?:class|interface|enum|record) %s\b)" % name, r"\1public \2", code, count=1)
            files.append("%s/%s.java" % (tmp, name))
            with open(files[-1], "w", encoding="utf-8") as f:
                f.write(IMPORTS + code)
        os.mkdir(tmp + "/out")
        r = run(["javac", "-proc:none", "-cp", tmp + "/out", "-sourcepath", tmp + "/out", "-processorpath", tmp + "/out", "-encoding", "UTF-8", "-d", tmp + "/out"] + files + [test_file], 90)
        if r.returncode:
            return 0.0, "does not compile: " + r.stderr[:300]
        jdk = os.path.realpath(re.search(r"java\.home = (.+)", run(["java", "-XshowSettings:properties", "-version"], 30).stderr)[1].strip())
        homes = sorted({os.path.realpath(os.path.expanduser("~")), pwd.getpwuid(os.getuid()).pw_dir, "/Users", "/Volumes"})
        rule = RULE.format(tmp=tmp, java=jdk + "/bin/java", jdk=jdk, private=" ".join('(subpath "%s")' % h for h in homes))
        name = os.path.splitext(os.path.basename(test_file))[0]
        try:
            r = run(["sandbox-exec", "-p", rule, jdk + "/bin/java", "-XX:-UsePerfData", "-Djava.awt.headless=true", "-cp", tmp + "/out", name], 25)
        except subprocess.TimeoutExpired:
            return 0.0, "endless loop"
        m = re.search(r"(\d+)/(\d+)(.*)", r.stdout, re.S)
        return (int(m[1]) / int(m[2]), m[0].strip()[:300]) if m else (0.0, (r.stdout + r.stderr)[:300])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
