import argparse
import csv
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from B import retrieve


class RankingTests(unittest.TestCase):
    def test_person_counts_for_only_the_closest_eligible_motorcycle(self):
        box = retrieve.Box
        bikes = [box(100, 100, 200, 160, .7), box(160, 100, 260, 160, .9)]
        people = [box(120, 65, 150, 130, .8), box(164, 68, 184, 132, .8),
                  box(218, 70, 238, 145, .9), box(400, 50, 440, 130, .99),
                  box(118, 145, 148, 220, .8)]
        self.assertEqual(retrieve.assigned_counts(bikes, people), [2, 1])
        # The equally distant bikes overlap; confidence breaks the geometric tie.
        self.assertEqual(retrieve.assigned_counts(bikes, [box(170, 70, 190, 150, .9)]), [0, 1])

    def test_rankings_use_different_primary_keys_and_filename_tiebreak(self):
        box = retrieve.Box
        person = box(135, 70, 145, 135, .9)
        scored = [retrieve.score_image(name, bikes, people) for name, bikes, people in [
            ('c.jpg', [], [person]),
            ('b.jpg', [box(100, 100, 200, 160, .99)], []),
            ('d.jpg', [box(100, 100, 200, 160, .5)], [person]),
            ('a.jpg', [box(100, 100, 200, 160, .5)], [person]),
        ]]
        self.assertEqual((scored[0]['max_motorcycle_confidence'], scored[0]['max_associated_people']), (0, 0))
        ranks = retrieve.rank_images(scored, k=3)
        self.assertEqual([(r['method'], r['rank'], r['sample_id']) for r in ranks], [
            ('baseline', 1, 'b'), ('baseline', 2, 'a'), ('baseline', 3, 'd'),
            ('proposed', 1, 'a'), ('proposed', 2, 'd'), ('proposed', 3, 'b'),
        ])


PREFIX = 'Day16-B-Dhaka-Traffic-v1/Raw_Dataset/test/'


class PipelineTests(unittest.TestCase):
    def test_freezes_protocol_then_exports_both_lists_from_one_prediction_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            args = argparse.Namespace(source=root / 'source.zip', weights=root / 'weights.pt',
                                      output=root / 'run', device='cpu')
            args.weights.write_bytes(b'test checkpoint')
            with zipfile.ZipFile(args.source, 'w') as archive:
                for name in ['a.jpg', 'b.jpg']:
                    archive.writestr(PREFIX + name, b'test image')

            def predict(inputs, options, protocol):
                self.assertEqual(json.loads((args.output / 'protocol.json').read_text()), protocol)
                self.assertEqual([p.name for p in inputs], ['a.jpg', 'b.jpg'])
                bike = retrieve.Box(100, 100, 200, 160, .5)
                return ([('b.jpg', [bike], []), ('a.jpg', [], [])], {'device': options.device})

            retrieve.run_pipeline(args, predict=predict, expected=2, k=1)
            with (args.output / 'ranked.csv').open(newline='') as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual([(r['method'], r['rank'], r['sample_id'], r['filename']) for r in rows],
                             [('baseline', '1', 'b', 'b.jpg'), ('proposed', '1', 'a', 'a.jpg')])
            self.assertNotIn('verified', rows[0])
            run = json.loads((args.output / 'run.json').read_text())
            self.assertEqual(run['images_processed'], 2)
            self.assertEqual(run['device'], 'cpu')
            self.assertIn('ranked_sha256', run)
            with self.assertRaises(FileExistsError):
                retrieve.run_pipeline(args, predict=predict, expected=2, k=1)



class InputTests(unittest.TestCase):
    def test_extracts_only_images_in_sorted_order_and_preserves_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with zipfile.ZipFile(root / 'source.zip', 'w') as archive:
                archive.writestr(PREFIX + 'b.jpg', b'two')
                archive.writestr(PREFIX + 'a.jpg', b'one')
                archive.writestr(PREFIX + '_annotations.coco.json', b'not read')
            images = retrieve.extract_images(root / 'source.zip', root / 'images', expected=2)
            self.assertEqual([path.name for path in images], ['a.jpg', 'b.jpg'])
            self.assertEqual([path.read_bytes() for path in images], [b'one', b'two'])
            self.assertEqual(set((root / 'images').iterdir()), set(images))

    def test_rejects_unsafe_members_before_writing_images(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with zipfile.ZipFile(root / 'source.zip', 'w') as archive:
                archive.writestr(PREFIX + 'a.jpg', b'one')
                archive.writestr(PREFIX + '../escape.jpg', b'bad')
            with self.assertRaisesRegex(ValueError, 'Unsafe ZIP path'):
                retrieve.extract_images(root / 'source.zip', root / 'images', expected=1)
            self.assertFalse((root / 'images').exists())

    def test_rejects_bad_image_crc(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / 'source.zip'
            with zipfile.ZipFile(source, 'w') as archive:
                archive.writestr(PREFIX + 'a.jpg', b'unique image bytes')
            source.write_bytes(source.read_bytes().replace(b'unique image bytes', b'broken image bytes'))
            with self.assertRaisesRegex(zipfile.BadZipFile, 'CRC'):
                retrieve.extract_images(source, root / 'images', expected=1)
            self.assertFalse((root / 'images').exists())
