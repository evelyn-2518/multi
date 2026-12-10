import subprocess
import sys
import os
import tempfile

def run_main(args):
    return subprocess.run([sys.executable, 'main.py'] + args, capture_output=True, text=True)

def test_cli_success():
    content = "a,b\n1,2\n3,4\n5,6\n"
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv') as f:
        f.write(content)
        path = f.name
    try:
        result = run_main([path])
        assert result.returncode == 0
        assert "a" in result.stdout
        assert "b" in result.stdout
    finally:
        os.unlink(path)

def test_cli_file_not_found():
    result = run_main(['nonexistent_file.csv'])
    assert result.returncode != 0
    assert "does not exist" in result.stderr

def test_cli_no_numeric_columns():
    content = "a,b\nx,y\nz,w\n"
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.csv') as f:
        f.write(content)
        path = f.name
    try:
        result = run_main([path])
        assert result.returncode != 0
        assert "No numeric columns" in result.stderr
    finally:
        os.unlink(path)
