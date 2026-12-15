"""앱에 넣을 기본 데이터를 만듭니다. 앱이 처음 켜지거나 통신이 안 될 때 이것을 씁니다.

    python3 scripts/export_snapshot.py <앱 저장소 경로>
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGET = "Packages/Core/Dynamic/AppResources/Sources/AppResources/FestivalSnapshot"


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    subprocess.run([sys.executable, "-I", os.path.join(ROOT, "scripts", "build.py")], check=True)
    target = os.path.join(os.path.abspath(sys.argv[1]), TARGET)
    shutil.rmtree(target, ignore_errors=True)
    os.makedirs(target)
    for name in ("api", "images"):
        shutil.copytree(os.path.join(ROOT, "_site", name), os.path.join(target, name))
    print(f"넣었습니다: {target}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
