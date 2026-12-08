"""Publish the four private liner assets after ordinary-client acceptance."""
import hashlib
import os
from pathlib import Path
import shutil
import sys
import tempfile

lab = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(lab / "Tools/Surface577"))
from diagnose import module, read, write
from check_frames import PARTS


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    evidence = lab / "Automation/Evidence/Cabin608"
    host = lab / "Automation/Work/Release382Assets"
    scope = Path("Content/Wayfarer/Inspection608/Liner")
    acceptance = read(evidence / "normal-r1/acceptance-verified.json")
    assert acceptance["passed"] and acceptance["version"] == 608
    assets = read(evidence / "native/assets.json")["assets"]
    assert set(assets) == {(scope / (name + ".uasset")).as_posix() for name in PARTS}
    guard = module("liner608_install_guard", lab / "Tools/World279/native.py")
    guard.idle(host)
    guard.idle(lab)
    assert (lab / scope).resolve() == lab / scope and (host / scope).resolve() == host / scope
    for rel, expected in assets.items():
        assert digest(host / rel) == expected, rel
        dst = lab / rel
        assert dst.resolve().is_relative_to((lab / scope).resolve()) and not dst.is_symlink()
        assert not dst.exists() or digest(dst) == expected, rel
    output = lab / scope
    output.mkdir(parents=True, exist_ok=True)
    for rel, expected in assets.items():
        dst = lab / rel
        if dst.exists():
            continue
        # Publish without overwriting any asset an editor may have created.
        with tempfile.NamedTemporaryFile(dir=output, delete=False) as tmp:
            staged = Path(tmp.name)
        try:
            shutil.copyfile(host / rel, staged)
            assert digest(staged) == expected
            try:
                os.link(staged, dst)
            except FileExistsError:
                assert digest(dst) == expected, rel
        finally:
            staged.unlink(missing_ok=True)
    assert all(digest(lab / rel) == expected for rel, expected in assets.items())
    write(evidence / "asset-installation.json", dict(installed=True, assets=assets,
          privateOnly=True, existingAssetsOverwritten=False, personalSaveAccessed=False,
          rollback="Restore the previous game and original binding of these four meshes. The original assets remain in Content/Wayfarer/Meshes."))
    print("Four verified private liner assets installed.")


if __name__ == "__main__":
    main()
