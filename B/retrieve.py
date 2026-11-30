"""Day16 B: rank the local Dhaka image pool without source annotations."""

import argparse
import csv
import hashlib
import json
import math
import os
import platform
import re
import sys
import time
import zipfile
from datetime import datetime, timezone
from dataclasses import dataclass
from pathlib import Path


PREFIX = 'Day16-B-Dhaka-Traffic-v1/Raw_Dataset/test/'


def extract_images(source, destination, *, expected=78):
    """Validate paths and image CRCs before writing the flat, JPEG-only pool."""
    members = {}
    with zipfile.ZipFile(source) as archive:
        for item in archive.infolist():
            name = item.orig_filename
            if any(not re.fullmatch(r'[A-Za-z0-9_.-]+', part) or part in {'.', '..'}
                   for part in name.removesuffix('/').split('/')):
                raise ValueError(f'Unsafe ZIP path: {name!r}')
            if not name.startswith(PREFIX) or not name.lower().endswith('.jpg'):
                continue
            filename = name[len(PREFIX):]
            if '/' in filename or filename.split('.')[0].upper() in {
                'CON', 'PRN', 'AUX', 'NUL', *(f'COM{i}' for i in range(10)),
                *(f'LPT{i}' for i in range(10)),
            }:
                raise ValueError(f'Unsafe ZIP path: {name!r}')
            key = filename.casefold()
            if key in members:
                raise ValueError(f'Duplicate ZIP image: {name!r}')
            members[key] = (filename, item)
        if len(members) != expected:
            raise ValueError(f'Expected {expected} ZIP images, found {len(members)}')
        # Read only these members. ZipFile.read verifies each image CRC.
        images = [(filename, archive.read(item)) for filename, item in sorted(members.values())]
    destination.mkdir()
    paths = []
    for filename, data in images:
        path = destination / filename
        with path.open('xb') as handle:
            handle.write(data)
        paths.append(path)
    return paths


# Frozen before inference; fractions are relative to the box named in each key.
GEOMETRY = {
    'anchor_person_height_fraction': 0.75,
    'bike_side_margin_width_fraction': 0.20,
    'bike_top_margin_height_fraction': 0.40,
    'bike_bottom_margin_height_fraction': 0.15,
}


@dataclass(frozen=True)
class Box:
    x1: float
    y1: float
    x2: float
    y2: float
    confidence: float


def assigned_counts(bikes, people):
    """Assign each person to at most one geometrically eligible motorcycle."""
    counts = [0] * len(bikes)
    for person in people:
        x = (person.x1 + person.x2) / 2
        h = person.y2 - person.y1
        y = person.y1 + GEOMETRY['anchor_person_height_fraction'] * h
        choices = []
        for index, bike in enumerate(bikes):
            w, height = bike.x2 - bike.x1, bike.y2 - bike.y1
            if w <= 0 or height <= 0:
                continue
            cx, cy = (bike.x1 + bike.x2) / 2, (bike.y1 + bike.y2) / 2
            side = GEOMETRY['bike_side_margin_width_fraction'] * w
            top = GEOMETRY['bike_top_margin_height_fraction'] * height
            bottom = GEOMETRY['bike_bottom_margin_height_fraction'] * height
            if (bike.x1 - side <= x <= bike.x2 + side
                    and bike.y1 - top <= y <= bike.y2 + bottom
                    and person.y1 + h / 2 <= cy):
                distance = ((x - cx) / w) ** 2 + ((y - cy) / height) ** 2
                choices.append((distance, -bike.confidence, bike.x1, bike.y1, bike.x2, bike.y2, index))
        if choices:
            counts[min(choices)[-1]] += 1
    return counts


def score_image(filename, bikes, people):
    return {
        'sample_id': Path(filename).stem,
        'filename': filename,
        'max_motorcycle_confidence': max((bike.confidence for bike in bikes), default=0),
        'max_associated_people': max(assigned_counts(bikes, people), default=0),
        'motorcycle_boxes': len(bikes),
        'person_boxes': len(people),
    }


def rank_images(scored, *, k):
    if not 1 <= k <= len(scored):
        raise ValueError(f'K={k} cannot be drawn from {len(scored)} images')
    ranked = []
    for method, key in [('baseline', 'max_motorcycle_confidence'), ('proposed', 'max_associated_people')]:
        ordered = sorted(scored, key=lambda row: (-row[key], row['filename']))
        ranked.extend({'method': method, 'rank': i, **row} for i, row in enumerate(ordered[:k], 1))
    return ranked


DETECTOR = {
    'classes': [0, 3],  # COCO person and motorcycle
    'conf': 0.25,
    'imgsz': 640,
    'max_det': 300,
    'batch': 1,
    'rect': True,
}
CLASS_NAMES = {0: 'person', 3: 'motorcycle'}


def describe_file(path):
    with path.open('rb') as handle:
        digest = hashlib.file_digest(handle, 'sha256').hexdigest()
    return {'path': str(path.resolve()), 'sha256': digest}


def predict_yolo(images, args, protocol):
    os.environ['YOLO_CONFIG_DIR'] = str((args.output / 'ultralytics').resolve())
    os.environ['YOLO_OFFLINE'] = 'true'
    os.environ['YOLO_AUTOINSTALL'] = 'false'
    start = time.perf_counter()
    import torch
    import ultralytics
    from ultralytics import YOLO

    imports_s = time.perf_counter() - start
    start = time.perf_counter()
    # Local PyTorch checkpoints must come from a trusted source.
    model = YOLO(str(args.weights.resolve()), task='detect')
    if {index: model.names.get(index) for index in CLASS_NAMES} != CLASS_NAMES:
        raise ValueError('Checkpoint does not have the expected COCO class mapping')
    load_s = time.perf_counter() - start
    if args.device != 'cpu':
        # Torch 2.5 cannot reset allocator counters before lazy CUDA init.
        torch.cuda.init()
        torch.cuda.reset_peak_memory_stats(int(args.device))
    start = time.perf_counter()
    predictions = []
    dimensions = set()
    for result in model.predict(str(images[0].parent.resolve()), stream=True,
                                device=args.device, save=False, verbose=False,
                                **protocol['detector']):
        by_class = {index: [] for index in CLASS_NAMES}
        dimensions.add(tuple(result.orig_shape))
        for x1, y1, x2, y2, confidence, class_id in result.boxes.data.cpu().tolist():
            if class_id not in by_class:
                raise ValueError(f'Unexpected class {class_id} in {result.path}')
            if (not all(map(math.isfinite, (x1, y1, x2, y2, confidence)))
                    or not 0 <= confidence <= 1 or x2 < x1 or y2 < y1):
                raise ValueError(f'Invalid box in {result.path}')
            if x1 < x2 and y1 < y2:
                by_class[class_id].append(Box(x1, y1, x2, y2, confidence))
        predictions.append((Path(result.path).name, by_class[3], by_class[0]))
    device = model.predictor.device
    predictor_model = model.predictor.model
    stats = {
        'device': str(device), 'python': platform.python_version(), 'torch': torch.__version__,
        'ultralytics': ultralytics.__version__, 'original_hw': sorted(dimensions),
        'precision': 'fp16' if predictor_model.fp16 else 'fp32',
        'end_to_end': bool(predictor_model.end2end),
        'import_seconds': imports_s, 'load_seconds': load_s,
        'predict_seconds': time.perf_counter() - start,
    }
    if device.type == 'cuda':
        stats.update(gpu=torch.cuda.get_device_name(device),
                     torch_peak_allocated_bytes=torch.cuda.max_memory_allocated(device),
                     torch_peak_reserved_bytes=torch.cuda.max_memory_reserved(device))
    return predictions, stats


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def write_csv(path, rows):
    with path.open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def run_pipeline(args, *, predict=predict_yolo, expected=78, k=20):
    start = time.perf_counter()
    started_at = datetime.now(timezone.utc).isoformat()
    output = args.output.resolve()
    if output.is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError('Output must be outside the repository')
    if not 1 <= k <= expected:
        raise ValueError(f'K={k} cannot be drawn from {expected} images')
    protocol = {
        'source': describe_file(args.source), 'weights': describe_file(args.weights),
        'script': describe_file(Path(__file__)), 'requested_device': args.device,
        'pool': PREFIX, 'expected_images': expected, 'evaluation_unit': 'image', 'k': k,
        'scenario': 'One motorcycle carrying at least three people, including its driver.',
        'verification_rule': 'Visually confirm three or more people riding the same motorcycle. '
                             'Do not count people on nearby vehicles or pedestrians; record uncertainty separately.',
        'source_annotations_used': False, 'seed': None,
        'baseline': 'Descending maximum motorcycle confidence; 0 without a motorcycle detection.',
        'proposed': 'Descending maximum associated-person count on any single motorcycle; '
                    '0 without an association.',
        'ranking_tiebreak': 'Ascending original JPG filename for both methods.',
        'association': 'Require the person anchor (center x, 75% down the box) in the expanded '
                       'motorcycle box and the person midpoint no lower than the motorcycle midpoint. '
                       'Assign each person to at most one eligible motorcycle by squared distance '
                       'to its center, normalized separately by motorcycle width and height; ties '
                       'prefer higher motorcycle confidence then ascending xyxy coordinates.',
        'geometry': GEOMETRY, 'detector': DETECTOR,
        'class_names': {str(index): name for index, name in CLASS_NAMES.items()},
    }
    output.mkdir()  # Never overwrite an earlier run.
    write_json(output / 'protocol.json', protocol)
    images = extract_images(args.source, output / 'images', expected=expected)
    predictions, runtime = predict(images, args, protocol)
    predicted_names = [filename for filename, _, _ in predictions]
    if sorted(predicted_names) != [p.name for p in images]:
        raise ValueError('Detector did not return exactly one prediction for every pool image')
    scores = [score_image(filename, bikes, people) for filename, bikes, people in predictions]
    scores.sort(key=lambda row: row['filename'])
    ranked = rank_images(scores, k=k)
    write_csv(output / 'scores.csv', scores)
    write_csv(output / 'ranked.csv', ranked)
    write_json(output / 'run.json', {
        **runtime, 'started_utc': started_at, 'finished_utc': datetime.now(timezone.utc).isoformat(),
        'elapsed_seconds': time.perf_counter() - start,
        'argv': sys.argv, 'images_processed': len(scores), 'ranked_rows': len(ranked),
        'ranked_sha256': describe_file(output / 'ranked.csv')['sha256'],
        'protocol_sha256': describe_file(output / 'protocol.json')['sha256'],
    })
    return len(ranked)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', required=True, type=Path, help='Local Dhaka Traffic v1 ZIP')
    parser.add_argument('--weights', required=True, type=Path, help='Trusted local yolo26n.pt')
    parser.add_argument('--output', required=True, type=Path, help='New run directory outside the repository')
    parser.add_argument('--device', default='0', help='Integer CUDA device index, or cpu (default: 0)')
    args = parser.parse_args()
    if args.device != 'cpu' and not re.fullmatch(r'[0-9]+', args.device):
        parser.error('--device must be a CUDA index or cpu')
    if args.weights.name != 'yolo26n.pt':
        parser.error('--weights must be the local yolo26n.pt checkpoint')
    rows = run_pipeline(args)
    print(f'Wrote {rows} ranking rows to {args.output / "ranked.csv"}')


if __name__ == '__main__':
    main()
