"""Pin the visible grey roof ahead of the spine rail to the installed FBX face order."""
import numpy as np
from PIL import Image, ImageDraw

from berth_panels653 import L, family, read, ref, screen, surfaces, write


def main():
    dest = L / "Automation/Evidence/Roof663"
    dest.mkdir(exist_ok=True)
    tri, parts, slots, _ = surfaces()
    hull = parts == "part_02484"
    local = tri[hull]
    cross = np.cross(local[:, 1] - local[:, 0], local[:, 2] - local[:, 0])
    slope = np.abs(cross[:, 2]) / np.maximum(np.linalg.norm(cross, axis=1), 1e-12)
    allowed = ((slots[hull] == "mat_0239") & (local[:, :, 0].min(1) >= 427.9)
               & (local[:, :, 0].max(1) <= 660.1) & (np.abs(local[:, :, 1]).max(1) < 250)
               & (local[:, :, 2].min(1) > 280) & (slope > .9))
    indices = np.flatnonzero(allowed)
    assert len(indices) == 69
    scope = np.zeros(len(tri), dtype=bool)
    scope[hull] = allowed
    record = dict(source=ref(family / "candidate-stern-surface-p4/fbx/part_02484.fbx"),
                  part="part_02484", slot="mat_0239", faceNumbersZeroBased=indices.tolist(),
                  lowerUeCm=local[allowed].min((0,1)).round(2).tolist(),
                  upperUeCm=local[allowed].max((0,1)).round(2).tolist(), views={})
    for height in (720, 1080):
        folder = L / f"Automation/Evidence/BerthContact641/terminal/shipping/{height}"
        path = folder / "approach-near.png"
        frame = ref(path)
        assert frame["sha256"] == read(folder / "originals.json")[path.name]
        sample, = [row for row in read(folder/"phase-108.json")["presentationMetrics"]["samples"]
                   if row["file"] == path.name]
        camera = dict(eye=sample["camera"], rot=sample["rotation"], fov=sample["fov"])
        with Image.open(path) as source:
            image = source.convert("RGB")
        owners = screen(tri, camera, *image.size, step=2)
        selected = (owners >= 0) & scope[owners]
        yy, xx = np.nonzero(selected)
        box = [int(xx.min()*2), int(yy.min()*2), int(xx.max()*2), int(yy.max()*2)]
        # Leave the native surface shading intact; outline the sampled boundary only.
        padded = np.pad(selected, 1)
        inside = (padded[:-2,1:-1] & padded[2:,1:-1] & padded[1:-1,:-2] & padded[1:-1,2:])
        ey, ex = np.nonzero(selected & ~inside)
        draw = ImageDraw.Draw(image)
        draw.point(list(zip((2*ex).tolist(),(2*ey).tolist())),fill="#ffca5c")
        image.save(dest/f"roof-scope-{height}.png")
        record["views"][str(height)] = dict(original=frame,camera=camera,exposure=sample["exposure"],
            boundsPx=box,stepPx=2,visibleSamples=len(xx))
    record["limit"] = "Source surface projection for work allocation. Includes six replacement exterior meshes; no turret or dynamic actors in the depth test. Bounds are visible samples, not a new mesh or visual improvement."
    write(dest/"scope.json",record)
    print({h:v["boundsPx"] for h,v in record["views"].items()})


if __name__ == "__main__":
    main()
