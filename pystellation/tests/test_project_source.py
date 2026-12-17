from pathlib import Path
import zipfile

import pytest

from pystellation.project_source import ProjectSourceError, prepare_project


def test_prepare_zip_detects_wrapper_root(tmp_path: Path):
    archive = tmp_path / 'demo.zip'
    with zipfile.ZipFile(archive, 'w') as z:
        z.writestr('demo/main.py', 'print("ok")\n')
        z.writestr('demo/pkg/helper.py', 'VALUE = 1\n')
    prepared = prepare_project(archive)
    try:
        assert prepared.display_name == 'demo.zip'
        assert prepared.root.name == 'demo'
        assert (prepared.root / 'main.py').is_file()
    finally:
        prepared.cleanup()


def test_prepare_zip_rejects_traversal(tmp_path: Path):
    archive = tmp_path / 'bad.zip'
    with zipfile.ZipFile(archive, 'w') as z:
        z.writestr('../escape.py', 'print("no")\n')
    with pytest.raises(ProjectSourceError):
        prepare_project(archive)
