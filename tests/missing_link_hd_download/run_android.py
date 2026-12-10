"""Run the production downloader/converter in isolated Android processes.

Requires an Android SDK, JDK, and one explicitly selected adb device. --network
also downloads the full pinned artwork recipe. It does not install/restart the game.
"""
import argparse
import os
from pathlib import Path
import shlex
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--sdk", type=Path, required=True)
parser.add_argument("--serial", required=True)
parser.add_argument("--scratch", type=Path, required=True)
parser.add_argument("--network", action="store_true")
args = parser.parse_args()
root = Path(__file__).resolve().parents[2]
args.scratch.mkdir(parents=True, exist_ok=True)
classes = args.scratch / "classes"
classes.mkdir(exist_ok=True)
java = Path(os.environ["JAVA_HOME"]) / "bin"
platform = args.sdk / "platforms/android-31/android.jar"
tools = args.sdk / "build-tools/35.0.0"
source = root / "Android/app/src/main/java/com/dishii/soh"
subprocess.run([str(java / "javac"), "-source", "8", "-target", "8", "-Xlint:-options", "-cp", str(platform), "-d", str(classes),
                str(source / "BundledMlAssets.java"), str(source / "MissingLinkHd.java"), str(Path(__file__).with_name("AndroidCheck.java"))], check=True)
jar = args.scratch / "check-classes.jar"
dex = args.scratch / "check.jar"
subprocess.run([str(java / "jar"), "cf", str(jar), "-C", str(classes), "."], check=True)
subprocess.run([str(tools / "d8"), "--min-api", "24", "--lib", str(platform), "--output", str(dex), str(jar)], check=True)
adb = [str(args.sdk / "platform-tools/adb"), "-s", args.serial]
remote = "/data/local/tmp/unbound-ml-download-check"


def call(*command, **kwargs):
    return subprocess.run(adb + list(command), check=True, **kwargs)


if subprocess.run(adb + ["shell", "test", "-e", remote], capture_output=True).returncode == 0:
    raise SystemExit("The remote test folder already exists; do not overwrite an active test.")
call("shell", "mkdir", remote)
try:
    call("push", str(dex), remote + "/check.jar", stdout=subprocess.DEVNULL)
    modes = ["fixtures"] + (["network"] if args.network else [])
    if args.network:
        call("push", str(root / "Android/app/src/main/assets/ml-hd-download.json"), remote + "/recipe.json", stdout=subprocess.DEVNULL)
    for mode in modes:
        command = ["app_process", "/system/bin", "com.dishii.soh.AndroidCheck", remote + "/" + mode]
        if mode == "network":
            command.append(remote + "/recipe.json")
        with (args.scratch / (mode + ".log")).open("w") as log:
            call("shell", "CLASSPATH=" + shlex.quote(remote + "/check.jar") + " " + shlex.join(command), stdout=log, stderr=subprocess.STDOUT)
        lines = (args.scratch / (mode + ".log")).read_text().splitlines()
        print(next(line for line in reversed(lines) if "passed" in line))
finally:
    call("shell", "rm", "-rf", remote)
