"""Hand-drawn (xkcd-style) explanatory figures for the project-update deck.

Schematics only: no measured results are drawn here. Facts shown (counts, sizes,
split, revision) come from data/manifests/annotation-seven100-v1.csv and
configs/storage.json. Run from the repo root:
    uv run --with matplotlib python reports/project-update/figures/make_figures.py
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
INK, TEAL, AMBER, RED, GRAY, BLUE = "#1F2A44", "#0F7C80", "#B7791F", "#B42318", "#6B7280", "#2563EB"
BG = "#F6F1E7"  # warm paper; must match deck background in style_deck.py
FILL = {"teal": "#D7F0EF", "amber": "#FBEBD0", "red": "#FBE0DD", "gray": "#EEF0F3", "blue": "#DCE8FD"}


def canvas(w=12, h=5.6):
    fig, ax = plt.subplots(figsize=(w, h))
    fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
    ax.set_xlim(0, 100); ax.set_ylim(0, 100 * h / w * 1.0 / (h / w)); ax.set_ylim(0, 100)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, fill="gray", edge=INK, size=15, weight="normal"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6,rounding_size=2",
                                fc=FILL.get(fill, fill), ec=edge, lw=2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, color=INK, weight=weight)


def arrow(ax, x0, y0, x1, y1, color=INK, text=None, size=12, rad=0.0):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="-|>", lw=2.2, color=color, mutation_scale=22,
                                connectionstyle=f"arc3,rad={rad}"))
    if text:
        ax.text((x0 + x1) / 2, (y0 + y1) / 2 + 3, text, ha="center", fontsize=size, color=color)


def save(fig, name):
    fig.savefig(OUT / name, dpi=200, bbox_inches="tight", facecolor=BG)
    plt.close(fig)
    print("wrote", name)


def fig01():
    fig, axes = plt.subplots(1, 3, figsize=(12, 4.6))
    fig.patch.set_facecolor(BG)
    notes = [("case_glare.png", "Glare / low light", "ball washed out\nby the light"),
             ("case_blur.png", "Motion blur", "ball smears into\na streak"),
             ("case_background.png", "Look-alike background", "ball colour ~\ncourt / fence")]
    for ax, (f, title, note) in zip(axes, notes):
        ax.imshow(plt.imread(ROOT / "reports/proposal/figures" / f))
        ax.set_xticks([]); ax.set_yticks([])
        for s in ax.spines.values():
            s.set_linewidth(2.5); s.set_color(INK)
        ax.set_title(title, fontsize=17, color=INK)
        ax.text(0.5, -0.1, note, transform=ax.transAxes, ha="center", va="top", fontsize=13, color=RED)
    fig.suptitle("Three ways a small, fast ball disappears", fontsize=19, color=INK, y=1.04)
    save(fig, "failure-modes.png")


def fig02():
    fig, ax = canvas()
    box(ax, 2, 42, 16, 16, "same\nframe", "gray", size=16)
    box(ax, 28, 66, 18, 14, "identity\n(no change)", "gray")
    box(ax, 28, 20, 18, 14, "preprocessing\nmethod", "teal")
    box(ax, 55, 39, 22, 22, "YOLO11n\nfrozen\n(same weights\n& settings)", "blue", size=13)
    box(ax, 84, 42, 14, 16, "paired\ncompare", "amber", size=15)
    arrow(ax, 19, 54, 27, 72, rad=-0.2); arrow(ax, 19, 46, 27, 28, rad=0.2)
    arrow(ax, 47, 73, 55, 55, rad=0.2); arrow(ax, 47, 27, 55, 45, rad=-0.2)
    arrow(ax, 77, 50, 83, 50)
    ax.text(50, 7, "Only the preprocessing changes -> differences belong to the method",
            ha="center", fontsize=15, color=TEAL)
    ax.text(66, 88, "one checkpoint, one threshold,\none image size for every arm", ha="center", fontsize=12, color=GRAY)
    save(fig, "paired-pipeline.png")


def fig03():
    fig, ax = canvas(12, 6)
    lanes = [("Glare / illumination", "Yu-Shu", "MSR", "Uformer\n(Flare7K++)", "amber"),
             ("Motion blur", "Chi-Han", "Wiener", "Richardson-Lucy", "teal"),
             ("Look-alike background", "Yuan Lin", "CLAHE (L only)", "decorrelation\nstretch", "blue")]
    ax.text(30, 94, "problem  /  owner", ha="center", fontsize=13, color=GRAY)
    ax.text(62, 94, "standard", ha="center", fontsize=13, color=GRAY)
    ax.text(87, 94, "second method", ha="center", fontsize=13, color=GRAY)
    for i, (prob, who, m1, m2, col) in enumerate(lanes):
        y = 68 - i * 24
        box(ax, 14, y, 32, 14, f"{prob}\n- {who}", col, size=14)
        box(ax, 53, y, 18, 14, m1, "gray", size=14)
        box(ax, 77, y, 20, 14, m2, "gray", size=13)
        arrow(ax, 47, y + 7, 52, y + 7); arrow(ax, 72, y + 7, 76, y + 7)
    box(ax, 4, 2, 92, 8, "shared: seven100-v1 frames  |  one YOLO11n  |  RGB uint8 in -> same-shape RGB uint8 out",
        "gray", size=13)
    save(fig, "method-map.png")


def fig04():
    fig, ax = canvas(12, 6)
    box(ax, 1, 66, 24, 18, "4 original videos\nSDR, 3840x2160\n(session 1)", "gray", size=13)
    box(ax, 1, 34, 24, 18, "3 new videos\nHLG -> fixed SDR view\n1920x1080 (session 2)", "gray", size=13)
    box(ax, 36, 50, 20, 18, "100 native\nframes\n(seven100-v1)", "teal", size=14)
    box(ax, 67, 66, 16, 16, "train\n90 frames", "teal", size=14)
    box(ax, 67, 34, 16, 16, "validation\n10 frames", "amber", size=14)
    arrow(ax, 26, 75, 35, 62, rad=-0.15); arrow(ax, 26, 43, 35, 56, rad=0.15)
    arrow(ax, 57, 62, 66, 73, rad=-0.15); arrow(ax, 57, 56, 66, 43, rad=0.15)
    ax.text(91, 58, "split by\nsession,\nnever by\nframe", ha="center", fontsize=13, color=RED)
    box(ax, 4, 4, 40, 14, "GitHub: code, configs,\nmanifests + checksums, docs", "blue", size=13)
    box(ax, 54, 4, 42, 14, "Hugging Face (private): videos, frames,\nlabels, splits - pinned revision 77e5428", "amber", size=12)
    save(fig, "data-release.png")


def fig05():
    fig, ax = canvas(12, 5.2)
    ax.add_patch(Circle((12, 60), 5, fc="#E8F27A", ec=INK, lw=2))
    ax.text(12, 40, "sharp ball", ha="center", fontsize=14)
    ax.text(25, 58, "*", fontsize=34, ha="center")
    ax.plot([33, 47], [60, 60], color=INK, lw=4)
    ax.text(40, 40, "linear-motion PSF\n(length, angle)", ha="center", fontsize=13)
    ax.text(54, 58, "=", fontsize=30, ha="center")
    ax.add_patch(FancyBboxPatch((60, 55), 22, 10, boxstyle="round,pad=0,rounding_size=5", fc="#E8F27A", ec=INK, lw=2, alpha=0.6))
    ax.text(71, 40, "observed streak", ha="center", fontsize=14)
    arrow(ax, 80, 72, 16, 72, color=TEAL, rad=0.12)
    ax.text(50, 96, "deblurring = undo the assumed PSF", ha="center", fontsize=15, color=TEAL)
    ax.text(25, 14, "Wiener:  W = H* / (|H|^2 + lambda)\none step, lambda caps the gain",
            ha="center", fontsize=13, color=INK)
    ax.text(75, 14, "Richardson-Lucy: repeat\nestimate *= H^T( observed / H estimate )",
            ha="center", fontsize=13, color=INK)
    save(fig, "blur-model.png")


def fig07():
    fig, ax = canvas(12, 5.6)
    for x0, title, boxes in [(4, "identity", [(30, 50, BLUE)]),
                             (52, "after method", [(30, 50, BLUE), (12, 72, RED), (38, 22, RED)])]:
        ax.add_patch(FancyBboxPatch((x0, 15), 42, 62, boxstyle="round,pad=0.4", fc="#FFFDF8", ec=INK, lw=2))
        ax.text(x0 + 21, 82, title, ha="center", fontsize=16)
        ax.add_patch(Circle((x0 + 30, 52), 2.2, fc="#E8F27A", ec=INK, lw=1.5))
        for bx, by, c in boxes:
            ax.add_patch(FancyBboxPatch((x0 + bx - 5, by - 6), 10, 10, boxstyle="square,pad=0", fc="none", ec=c, lw=2.5))
            if c == RED:
                ax.text(x0 + bx, by + 6, "?", fontsize=18, color=RED, ha="center")
    ax.text(73, 9, "3 boxes > 1 box ... but 2 may be false alarms", ha="center", fontsize=13, color=RED)
    ax.text(50, 0, "AI-proposed labels  ->  human review  ->  precision / recall / center error",
            ha="center", fontsize=14, color=TEAL)
    save(fig, "counts-not-accuracy.png")


def fig08():
    fig, ax = canvas(12, 5.6)
    rows = [("Illumination", [("MSR", True), ("Uformer", False)]),
            ("Deblurring", [("Wiener", True), ("Richardson-Lucy", True)]),
            ("Contrast", [("CLAHE", True), ("decorrelation", False)])]
    for i, (ws, methods) in enumerate(rows):
        y = 70 - i * 26
        box(ax, 3, y, 22, 14, ws, "gray", size=15)
        for j, (m, done) in enumerate(methods):
            x = 33 + j * 34
            box(ax, x, y, 28, 14, m, "teal" if done else "red", size=14)
            ax.text(x + 27, y + 15, "DONE" if done else "PENDING", fontsize=11, color=TEAL if done else RED,
                    rotation=-8, weight="bold")
    ax.text(50, 0, "pending methods raise an error - never a silent copy of the input", ha="center", fontsize=13, color=GRAY)
    save(fig, "status-board.png")


def fig10():
    fig, ax = canvas(12, 5.6)
    rows = [("session", "1 (original 4)", "2 (new 3)"), ("resolution", "3840x2160", "1920x1080"),
            ("input", "SDR", "HLG -> fixed SDR"), ("frames", "90", "10")]
    ax.text(42, 90, "train", ha="center", fontsize=17, color=TEAL)
    ax.text(74, 90, "validation", ha="center", fontsize=17, color=AMBER)
    for i, (k, a, b) in enumerate(rows):
        y = 72 - i * 17
        ax.text(14, y, k, ha="center", va="center", fontsize=15)
        box(ax, 30, y - 5, 24, 10, a, "teal", size=13)
        box(ax, 62, y - 5, 24, 10, b, "amber", size=13)
    ax.plot([90, 93, 93, 90], [75, 75, 18, 18], color=RED, lw=2.5)
    ax.text(95, 47, "all\nchange\ntogether", fontsize=13, color=RED, va="center")
    ax.text(50, 2, "-> differences mix method + session + domain; keep a separate final test set",
            ha="center", fontsize=13, color=RED)
    save(fig, "validation-limits.png")


def fig11():
    fig, ax = canvas(12, 4.6)
    steps = ["human\nlabel review", "tune on\ntrain frames\n(bounded)", "freeze\nsettings", "validation\ncomparison", "final\ntest set"]
    for i, s in enumerate(steps):
        x = 2 + i * 20
        box(ax, x, 38, 15, 24, s, "amber" if i == 0 else "gray", size=13)
        if i < len(steps) - 1:
            arrow(ax, x + 16, 50, x + 20, 50)
    ax.annotate("we are here", xy=(9.5, 64), xytext=(9.5, 88), ha="center", fontsize=14, color=RED,
                arrowprops=dict(arrowstyle="-|>", lw=2, color=RED))
    ax.text(50, 14, "labels gate every accuracy number; validation is never used for tuning",
            ha="center", fontsize=14, color=TEAL)
    save(fig, "next-steps.png")


def fig_illumination():
    fig, ax = canvas(12, 5.4)
    ax.text(50, 95, "glare: the light, not the ball, dominates the pixels", ha="center", fontsize=15, color=TEAL)
    box(ax, 2, 50, 18, 18, "observed\nimage", "gray", size=15)
    ax.text(24, 57, "=", fontsize=28, ha="center")
    box(ax, 28, 50, 20, 18, "illumination\n(smooth, bright)", "amber", size=14)
    ax.text(52, 57, "x", fontsize=24, ha="center")
    box(ax, 56, 50, 20, 18, "reflectance\n(ball, court)", "teal", size=14)
    arrow(ax, 77, 59, 84, 59)
    box(ax, 85, 50, 13, 18, "keep\nthis", "teal", size=14)
    box(ax, 4, 8, 42, 24, "MSR (standard)\nlog(image) - log(Gaussian blur)\nat 3 scales, then remap to RGB", "gray", size=13)
    box(ax, 54, 8, 42, 24, "Uformer (learned)\npretrained flare removal\n(Flare7K++), same RGB contract", "gray", size=13)
    save(fig, "illumination-method.png")


def fig_contrast():
    fig, ax = canvas(12, 5.4)
    ax.text(50, 95, "look-alike background: ball and court colours overlap", ha="center", fontsize=15, color=TEAL)
    # CLAHE: tiles with clipped local histograms
    for i in range(3):
        for j in range(3):
            ax.add_patch(FancyBboxPatch((6 + i * 12, 44 + j * 14), 10, 11, boxstyle="square,pad=0",
                                        fc=FILL["blue"], ec=INK, lw=1.5))
    ax.text(23, 34, "CLAHE: equalise each tile's\nlightness, clip to limit noise", ha="center", fontsize=13)
    # decorrelation: two overlapping colour clouds pulled apart
    for cx, cy, c in ((66, 62, AMBER), (72, 66, TEAL)):
        ax.add_patch(Circle((cx, cy), 7, fc=c, alpha=0.35, ec=c, lw=2))
    arrow(ax, 80, 64, 86, 64)
    for cx, cy, c in ((88, 54, AMBER), (95, 76, TEAL)):
        ax.add_patch(Circle((cx, cy), 4.5, fc=c, alpha=0.35, ec=c, lw=2))
    ax.text(80, 34, "decorrelation stretch: rotate RGB to\nprincipal axes, stretch, rotate back", ha="center", fontsize=13)
    ax.text(50, 8, "goal: a larger ball-vs-background colour/lightness gap for the same detector",
            ha="center", fontsize=13, color=GRAY)
    save(fig, "contrast-method.png")


def fig_gain():
    import numpy as np
    fig, ax = plt.subplots(figsize=(12, 4.2))
    fig.patch.set_facecolor(BG); ax.set_facecolor(BG)
    h = np.linspace(0, 1, 400)
    for lam, c in ((0.001, BLUE), (0.01, AMBER), (0.1, TEAL)):
        ax.plot(h, h / (h ** 2 + lam), color=c, lw=2.5, label=f"lambda = {lam}: peak {1 / (2 * np.sqrt(lam)):.1f}x")
    ax.set_xlabel("assumed transfer magnitude |H|", fontsize=13)
    ax.set_ylabel("restoration gain |W|", fontsize=13)
    ax.legend(fontsize=12, frameon=False)
    ax.set_title("Wiener gain |W| = |H| / (|H|^2 + lambda): smaller lambda, more amplification", fontsize=14, color=INK)
    save(fig, "wiener-gain-sketch.png")


if __name__ == "__main__":
    plt.xkcd(scale=1.2, length=120, randomness=2)
    plt.rcParams["font.family"] = ["Comic Sans MS"]
    for f in (fig01, fig02, fig03, fig04, fig_illumination, fig05, fig_gain, fig07, fig10, fig_contrast, fig08, fig11):
        f()
