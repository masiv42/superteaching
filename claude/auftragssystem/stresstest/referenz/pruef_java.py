import glob, os, shutil, subprocess, sys, tempfile
abgabe, test = sys.argv[1:3]; t = tempfile.mkdtemp(); q = [f for f in glob.glob(abgabe + "/src/**/*.java", recursive=True) if "test" not in os.path.basename(f).lower()]
t = os.path.realpath(t); umg = {"PATH": os.environ.get("PATH", ""), "HOME": t, "LANG": "de_DE.UTF-8"}; heim = os.path.expanduser("~")
# Abgegebener Code läuft ohne Netz, ohne Umgebungsvariablen und schreibt nur in seinen Ordner (macOS). Sonst nur ohne Umgebungsvariablen.
regel = '(version 1)(allow default)(deny network*)(deny file-write*)(allow file-write* (subpath "%s") (subpath "/dev"))(deny file-read-data %s)' % (t, " ".join('(subpath "%s/%s")' % (heim, x) for x in (".ssh", ".aws", ".config", ".claude", "Library/Keychains")))
kapsel = ["sandbox-exec", "-p", regel] if shutil.which("sandbox-exec") else []
r = subprocess.run(["javac", "-proc:none", "-encoding", "UTF-8", "-d", t] + q + [os.path.join(os.path.dirname(os.path.abspath(__file__)), "java", test + ".java")], capture_output=True, text=True, env=umg)
if r.returncode: print("0/1 kompiliert nicht:", r.stderr[:250]); sys.exit()
r = subprocess.run(kapsel + ["java", "-XX:-UsePerfData", "-cp", t, test], capture_output=True, text=True, timeout=20, env=umg, cwd=t); print(r.stdout if "/" in r.stdout else "0/1 " + r.stderr[:250])