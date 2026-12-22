"""Exercise the guest archive on the runner's filesystem without a tunnel."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'werkzeuge'))
import gastnetz
from test_launcher import sample

sync = gastnetz.duosync
with tempfile.TemporaryDirectory() as tmp:
    folder = Path(tmp) / 'Guest archive'
    data = sample([1, 2])
    name = '1234567890123456789_' + sync.digest(data) + '.sav'
    sync.store(folder, name, data)
    try:
        sync.store(folder, name, data)
    except FileExistsError:
        pass
    else:
        raise AssertionError('Duplicate overwrote a file')
    assert sync.versions(folder) == [name]
    assert sync.read_save(folder / name) == data
