"""Connected-component exercise on synthetic bright blobs, not real cell counting."""
import json
from pathlib import Path


def components(pixels, threshold=128, min_area=3):
    if not pixels or not pixels[0] or any(len(r) != len(pixels[0]) for r in pixels):
        raise ValueError("Rectangular non-empty image required")
    if not 0 <= threshold <= 255 or min_area < 1:
        raise ValueError("Invalid image-analysis parameters")
    if any(not isinstance(v, int) or isinstance(v, bool) or not 0 <= v <= 255 for row in pixels for v in row):
        raise ValueError("Image pixels must be integer bytes")
    h, w = len(pixels), len(pixels[0]); seen = set(); areas = []
    for y in range(h):
        for x in range(w):
            if (y, x) in seen or pixels[y][x] < threshold:
                continue
            stack=[(y,x)];seen.add((y,x));area=0
            while stack:
                yy,xx=stack.pop();area+=1
                for ny,nx in ((yy-1,xx),(yy+1,xx),(yy,xx-1),(yy,xx+1)):
                    if 0<=ny<h and 0<=nx<w and (ny,nx) not in seen and pixels[ny][nx]>=threshold:
                        seen.add((ny,nx));stack.append((ny,nx))
            if area>=min_area:areas.append(area)
    return sorted(areas)


def run():
    pixels=[[0]*40 for _ in range(32)]
    for y,x,value in [(3,3,200),(3,22,210),(20,3,220),(20,22,230)]:
        for yy in range(y,y+4):
            for xx in range(x,x+4):pixels[yy][xx]=value
    pixels[15][15]=255
    report={"setting":"Synthetic bright blobs, four 4x4 squares plus one single-pixel speckle", "retained_areas":components(pixels),
            "threshold_sensitivity":{str(t):len(components(pixels,t)) for t in (128,205,225)},
            "limitation":"Simple thresholding is sensitive to intensity and touching objects. No real microscopy or biological validation."}
    root=Path(__file__).resolve().parents[1]/"reports";root.mkdir(exist_ok=True)
    (root/"image_analysis.json").write_text(json.dumps(report,indent=2)+"\n")
    (root/"synthetic_image.pgm").write_text("P2\n40 32\n255\n"+"\n".join(" ".join(map(str,r)) for r in pixels)+"\n")
    print(json.dumps(report,indent=2))


if __name__=="__main__":run()
