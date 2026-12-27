"""Plot kill positions over each minimap to check the coordinate transform. Output: derived/plots/ (ignored)."""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from c9scout.maps import get_map, minimap_path  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("STL_DATA_DIR", ROOT.parent / "stl-hackathon-2026-grid-starter"))
OUT = ROOT / "derived" / "plots"
OUT.mkdir(parents=True, exist_ok=True)

games = pd.read_csv(DATA / "meta" / "games.csv", dtype=str)
games = games[games["title"] == "val"][["game_id", "map"]]
kills = pd.read_parquet(ROOT / "derived" / "kills.parquet").merge(games, on="game_id")
maps = sys.argv[1:] or kills["map"].value_counts().index[:4].tolist()

for name in maps:
    k = kills[kills["map"] == name].dropna(subset=["vx", "vy"])
    info = get_map(name)
    img = Image.open(minimap_path(name))
    w, h = img.size
    uv = [info.to_uv(x, y) for x, y in zip(k["vx"], k["vy"])]
    fig, ax = plt.subplots(figsize=(7, 7))
    ax.imshow(img)
    ax.scatter([u * w for u, _ in uv], [v * h for _, v in uv], s=4, c="red", alpha=0.5)
    ax.set_title(f"{name}: {len(k)} deaths")
    ax.axis("off")
    fig.savefig(OUT / f"verify_{name}.png", dpi=80, bbox_inches="tight")
    plt.close(fig)
    print("saved", OUT / f"verify_{name}.png")
