from pathlib import Path

import pytest

from deepwoken.database import Repository, import_wiki

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "sources" / "deepwoken-wiki"


@pytest.fixture(scope="session")
def imported(tmp_path_factory):
    temp = tmp_path_factory.mktemp("deepwoken")
    return temp / "test.db", import_wiki(SOURCE, temp / "test.db", ROOT / "data", temp / "reports")


@pytest.fixture
def repo(imported):
    with Repository(imported[0]) as result:
        yield result
