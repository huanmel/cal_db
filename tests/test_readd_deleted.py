"""A parameter removed from the CSV (soft-deleted) and later put back (TASK-10).

Before the fix, sync tried to INSERT a second row, hit the soft-deleted row's
MID, printed 'Skipped (conflict)', still reported '1 added' and stored the CSV
hash -- the parameter stayed deleted and every later sync repeated the message.
"""
from typer.testing import CliRunner

from calibrationdb.cal_db_cli import app
from calibrationdb.cal_db_util import CalibrationDatabase


def write_csv(path, rows):
    lines = ['Name,Value,COMMENT,DataType,Min,Max'] + [f'{n},{v}' for n, v in rows.items()]
    path.write_bytes(('\n'.join(lines) + '\n').encode('utf-8'))


def test_readded_parameter_is_revived(tmp_path):
    csv_path = tmp_path / 'cal.csv'
    db = CalibrationDatabase(str(tmp_path / 'cal.db'))
    write_csv(csv_path, {'A': '1,c1,uint8,0,10', 'B': '2,,,,'})
    db.sync_from_csv(str(csv_path))
    write_csv(csv_path, {'B': '2,,,,'})
    assert db.sync_from_csv(str(csv_path))[2] == ['A']          # deleted

    write_csv(csv_path, {'A': '5,back,uint16,0,99', 'B': '2,,,,'})
    added, changed, deleted, meta = db.sync_from_csv(str(csv_path), sync_comment='re-add')

    assert (added, changed, deleted, meta) == (['A'], [], [], [])
    row = db.get_parameters('A')[0]
    assert (row['Value'], row['COMMENT'], row['DataType'], row['Max']) == ('5', 'back', 'uint16', 99.0)
    log = db.get_parameter_log('A')
    assert [e['ChangeType'] for e in log] == ['add', 'delete', 'add']
    assert (log[0]['NewValue'], log[0]['SyncComment']) == ('5', 're-add')

    # the next sync has nothing left to do
    assert db.sync_from_csv(str(csv_path)) == ([], [], [], [])
    db.close()


def test_cli_sync_readd_no_conflict(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    csv_path = tmp_path / 'cal.csv'
    runner = CliRunner()
    write_csv(csv_path, {'A': '1,,,,'})
    assert runner.invoke(app, ['sync', '-f', 'cal.csv']).exit_code == 0
    write_csv(csv_path, {})
    assert runner.invoke(app, ['sync']).exit_code == 0
    write_csv(csv_path, {'A': '1,,,,'})

    r = runner.invoke(app, ['sync'])

    assert r.exit_code == 0, r.output
    assert 'conflict' not in r.output and '1 added' in r.output
    assert 'A=1' in runner.invoke(app, ['show', '-c']).output
    r = runner.invoke(app, ['sync'])
    assert '0 added, 0 changed, 0 deleted' in r.output
