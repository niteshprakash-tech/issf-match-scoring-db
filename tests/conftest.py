import pytest

from issf_db.db import connect, init_db


@pytest.fixture
def conn():
    c = connect()
    init_db(c)
    yield c
    c.close()
