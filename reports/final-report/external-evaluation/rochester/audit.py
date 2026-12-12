"""Audit the unmodified Rochester download; no detector or scoring is run."""

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

import av
from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[4]
DATA = ROOT / "data/external/rochester-tracknet-v1"


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    labels = DATA / "InPlayBalls_54min_vid_labels.csv"
    video = DATA / "InPlayBalls_54min_vid.mp4"
    with labels.open(newline="") as stream:
        reader = csv.DictReader(stream)
        assert reader.fieldnames == ["Frame", "Ball", "x", "y"]
        rows = list(reader)
    for index, row in enumerate(rows):
        assert int(row["Frame"]) == index
        assert row["Ball"] in ("0", "1")
        x, y = float(row["x"]), float(row["y"])
        assert (0 <= x <= 1 and 0 <= y <= 1) if row["Ball"] == "1" else (x == y == -1)

    # Inspection samples are selected without detector outputs. Tail labels are
    # displayed as uncertain, never promoted to verified negative examples.
    samples = {}
    for start in range(0, 12000, 1000):
        index = next(i for i in range(start, start + 1000) if rows[i]["Ball"] == "1")
        samples[index] = "visible"
    for start in (0, 4000, 8000):
        index = next(i for i in range(start, start + 4000) if rows[i]["Ball"] == "0")
        samples[index] = "publisher absent"
    for index in (12000, 12300, 12750):
        samples[index] = "tail: excluded from proposed comparison"

    cards = []
    frame_metadata = []
    with av.open(str(video)) as container:
        stream = container.streams.video[0]
        metadata = dict(width=stream.width, height=stream.height,
                        average_rate=str(stream.average_rate),
                        declared_frames=stream.frames,
                        duration_seconds=container.duration / av.time_base,
                        pixel_format=stream.codec_context.format.name,
                        time_base=str(stream.time_base))
        decoded = 0
        for index, frame in enumerate(container.decode(stream)):
            decoded += 1
            if index not in samples:
                continue
            image = frame.to_image().convert("RGB")
            assert image.size == (1920, 1080)
            image_path = DATA / f"audit-frame-{index:05d}.png"
            image.save(image_path)
            row = rows[index]
            visible = row["Ball"] == "1"
            center = [float(row["x"]) * image.width, float(row["y"]) * image.height] if visible else None
            card = Image.new("RGB", (640, 600), "white")
            thumbnail = image.resize((640, 360))
            draw = ImageDraw.Draw(thumbnail)
            if center:
                x, y = (v / 3 for v in center)
                draw.ellipse((x - 8, y - 8, x + 8, y + 8), outline="cyan", width=2)
            card.paste(thumbnail, (0, 30))
            draw = ImageDraw.Draw(card)
            draw.text((10, 8), f"Frame {index}: {samples[index]}", fill="black")
            if center:
                x, y = (round(v) for v in center)
                crop = image.crop((x - 64, y - 64, x + 64, y + 64))
                crop = crop.resize((192, 192))
                card.paste(crop, (10, 400))
                draw.text((215, 415), "128px native crop enlarged 1.5x", fill="black")
                draw.text((215, 440), f"Published center: {center[0]:.2f}, {center[1]:.2f}", fill="black")
            else:
                draw.text((10, 415), "No ball center in publisher CSV; not independently certified.", fill="black")
            cards.append(card)
            frame_metadata.append(dict(frame=index, timestamp_seconds=float(frame.time),
                                       label=row, center_pixels=center, status=samples[index],
                                       image=image_path.name, sha256=sha256(image_path)))
    assert decoded == len(rows), (decoded, len(rows))
    sheets = []
    for offset in range(0, len(cards), 6):
        sheet = Image.new("RGB", (1920, 1200), "#cccccc")
        for position, card in enumerate(cards[offset:offset + 6]):
            sheet.paste(card, ((position % 3) * 640, (position // 3) * 600))
        path = DATA / f"audit-sheet-{offset // 6 + 1}.jpg"
        sheet.save(path, quality=95)
        sheets.append(path.name)
    record = dict(
        schema_version=1, dataset="Rochester TrackNet-Pickleball public example",
        upstream_revision="6c15f954df708d9f153abdc25a4a4ec34d3b5386",
        video_source="https://drive.google.com/file/d/1_IttM4H7DOy-TL_xemQOnQhvGvwnt7TG/view",
        labels_source="https://drive.google.com/file/d/198jLZ56IMKi0wlC45YRw_Suvx_nklPa9/view",
        files={p.name: dict(bytes=p.stat().st_size, sha256=sha256(p)) for p in (video, labels)},
        video=metadata, decoded_frames=decoded, label_rows=len(rows),
        ball_counts=dict(Counter(r["Ball"] for r in rows)),
        proposed_comparison=dict(frame_range_zero_based_half_open=[0, 12000],
                                 ball_counts=dict(Counter(r["Ball"] for r in rows[:12000])),
                                 reason="Pinned upstream evaluation uses [0,12000); authors describe only first 12000 frames as labeled"),
        labels_contract="One normalized ball center and presence flag per decoded frame; no bounding boxes",
        license_status="No explicit license file found in pinned upstream tree; public download does not establish redistribution permission",
        inference_run=False, samples=frame_metadata, audit_sheets=sheets,
    )
    (DATA / "audit.json").write_text(json.dumps(record, indent=2) + "\n")
    print(json.dumps({k: v for k, v in record.items() if k != "samples"}, indent=2))


if __name__ == "__main__":
    main()
