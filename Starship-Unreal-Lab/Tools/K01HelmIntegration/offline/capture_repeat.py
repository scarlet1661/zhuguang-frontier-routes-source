"""How much do screenshots of one cooked round differ between launches of the same measurement client?

    capture_repeat.py native-r32i perf-client perf-client-stable --launches 3

Each named client folder (under Automation/Evidence/K01HelmIntegration, built by perf/build_perf_client.py) mounts
the same round `--launches` times through perf_ab.launch, so the mount, guard and desktop checks are the acceptance
ones. The first-pass screenshot of every camera is kept per launch, every pair of launches of one client is
compared, and the screenshots are deleted. Reported per camera: share of pixels more than 8 grey levels apart
(worst pair and mean over pairs) and mean absolute difference. Nothing is written into any native-rNN folder.
"""
import argparse
import itertools
import shutil
import statistics
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import perf_ab as ab  # noqa: E402


def differ(left, right):
    a, b = Image.open(left).convert("L"), Image.open(right).convert("L")
    diff = ImageChops.difference(a, b)
    histogram = diff.histogram()
    return sum(histogram[9:]) / (a.width * a.height) * 100, ImageStat.Stat(diff).mean[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("native")
    parser.add_argument("clients", nargs="+")
    parser.add_argument("--launches", type=int, default=3)
    parser.add_argument("--height", type=int, choices=(720, 1080), default=1080)
    parser.add_argument("--label", default="")
    args = parser.parse_args()
    ab.check(ab.guard.normal_token(ab.guard.kernel.GetCurrentProcess()) and not ab.STOP.exists() and args.launches > 1,
             "Stop, elevated token or a single launch")
    native = ab.EVIDENCE / args.native
    before, expected = ab.desktop_five()
    ab.check(before == expected, "Desktop R22 selection differs before capturing")
    probes = {}
    for folder in args.clients:
        probe = ab.load(ab.EVIDENCE / folder / "build.json")
        probe["exe"] = str(ab.EVIDENCE / folder / probe["binary"])
        ab.check(ab.digest(Path(probe["exe"])) == probe["sha256"] and probe["r22ReferenceExeSHA256"] == expected[ab.EXE],
                 ("Measurement client", folder))
        probes[folder] = probe
    ab.OUT.mkdir(exist_ok=True)
    tag = f"capture-repeat-{args.native}-{args.height}" + ("-" + args.label if args.label else "")
    work, log = ab.OUT / (tag + "-shots"), ab.OUT / (tag + ".log")
    ab.check(not work.exists(), "Screenshots of an earlier repeat are still present")
    result = dict(native=args.native, height=args.height, launches=args.launches, thresholdGreyLevels=8, clients={})
    try:
        with ab.acceptance_session(), ab.reserve("cook", timeout=600):
            for index in range(args.launches):  # clients alternate so machine drift does not favour one
                for folder in args.clients:
                    ab.launch(native, args.height, log, probes[folder], 0, (), 0, work / folder / str(index))
                    print("captured", folder, index, flush=True)
        after, _ = ab.desktop_five()
        ab.check(after == before, "Desktop R22 selection changed while capturing")
        for folder in args.clients:
            cameras = sorted(p.stem for p in (work / folder / "0").glob("*.png"))
            rows = {}
            for camera in cameras:
                pairs = [differ(work / folder / str(i) / (camera + ".png"), work / folder / str(j) / (camera + ".png"))
                         for i, j in itertools.combinations(range(args.launches), 2)]
                rows[camera] = dict(changedPercentWorst=round(max(p[0] for p in pairs), 3),
                                    changedPercentMean=round(statistics.mean(p[0] for p in pairs), 3),
                                    meanAbsWorst=round(max(p[1] for p in pairs), 3))
            result["clients"][folder] = dict(sha256=probes[folder]["sha256"],
                                             observerSHA256=probes[folder]["diffProof"]["perfInlSHA256"], cameras=rows)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    ab.write(ab.OUT / (tag + ".json"), result)
    for folder, record in result["clients"].items():
        print(folder)
        for camera, row in record["cameras"].items():
            print("  ", camera.ljust(12), row)


if __name__ == "__main__":
    main()
