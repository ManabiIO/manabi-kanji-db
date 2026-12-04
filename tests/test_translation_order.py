from contextlib import closing
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest

import yaml

from kanjidb.database import build
from kanjidb.yamlio import load


class TranslationOrderTests(unittest.TestCase):
    def test_translation_and_story_can_precede_their_labels(self):
        project = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for folder in ("content", "data", "sources"):
                (root / folder).mkdir()
            shutil.copyfile(project / "sources/registry.yaml", root / "sources/registry.yaml")
            for file in (*sorted((project / "data").glob("*.yaml")), project / "data/joyo-printed-form-pairs.tsv"):
                shutil.copyfile(file, root / "data" / file.name)
            examples = project / "data/joyo-main-table-examples.tsv"
            if examples.is_file():
                shutil.copyfile(examples, root / "data" / examples.name)
            codh = project / "data/codh-te00039"
            if codh.is_dir():
                shutil.copytree(codh, root / "data/codh-te00039")
            catalogue = project / "data/codh-tensho-catalogue"
            if catalogue.is_dir():
                shutil.copytree(catalogue, root / "data/codh-tensho-catalogue")

            content = root / "content"
            story = project / "content/stories/en/story-en-u4f11.yaml"
            shutil.copyfile(story, content / "01-story.yaml")
            source = load(project / "content/labels/visual-u6728-tree.yaml")
            for binding in load(story)["story"]["occurrences"]:
                name = binding["labelClaim"] + ".yaml"
                shutil.copyfile(project / "content/labels" / name, content / name)

            translation = dict(source, id="visual-u6728-tree-de", locale="de", claimText="Baum",
                               localizedRevision="tree-de-v1", status="candidate", review={"state": "pending"},
                               translationOf={"claim": source["id"], "locale": "en",
                                              "textRevision": source["localizedRevision"]})
            (content / "00-translation.yaml").write_text(
                yaml.safe_dump(translation, allow_unicode=True, sort_keys=False), encoding="utf-8"
            )
            output = root / "output.sqlite"
            build(root, output)
            with closing(sqlite3.connect(output)) as connection:
                self.assertEqual(connection.execute("PRAGMA foreign_key_check").fetchall(), [])
                self.assertEqual(connection.execute("""
                    SELECT locale, text, translation_of_claim, translation_source_locale,
                           translation_source_revision FROM localized_text WHERE claim_id=?
                """, (translation["id"],)).fetchone(), (
                    "de", "Baum", source["id"], "en", source["localizedRevision"],
                ))
                self.assertEqual(connection.execute("""
                    SELECT label_claim_id FROM story_occurrence WHERE claim_id=? ORDER BY ordinal
                """, ("story-en-u4f11",)).fetchall(), [("visual-u4ebb-person",), ("visual-u6728-tree",)])
