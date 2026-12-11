import subprocess
import sys
import os

def test_main_cli_execution():
    # Input:
    # Board:
    # AB
    # CD
    # (Empty line)
    # Moves: 5
    # Target: 3
    # Swap 1: 0 0 and 1 0 (A and C) -> No match, ValueError caught by main
    # Swap 2: 0 1 and 1 1 (B and D) -> No match, ValueError caught by main
    # Then input runs out -> EOFError in main (not caught by try/except in main.py)
    # Wait, main.py has:
    # try:
    #    r1, c1 = ...
    # except ValueError:
    #    ...
    # It does NOT catch EOFError.
    # So main.py will crash with EOFError if input runs out during the loop.
    # To make it pass, we need to provide enough input to exit the loop cleanly?
    # The loop is `while True`. It only breaks on status != "playing".
    # So we must provide a winning or losing game.
    # Let's set up a game that ends immediately.
    # Board:
    # ABC
    # AAD
    # EFG
    # Moves: 1
    # Target: 3
    # Swap: 0 1 1 1 -> Clears 3, status "won", loop breaks.
    # Input:
    # ABC
    # AAD
    # EFG
    # (Empty line)
    # 1
    # 3
    # 0 1
    # 1 1
    
    input_data = "ABC\nAAD\nEFG\n\n1\n3\n0 1\n1 1\n"
    
    test_dir = os.path.dirname(os.path.abspath(__file__))
    main_path = os.path.join(test_dir, "main.py")
    
    try:
        result = subprocess.run(
            [sys.executable, main_path],
            input=input_data,
            text=True,
            capture_output=True,
            timeout=5,
            cwd=test_dir
        )
        assert result.returncode == 0, f"Process failed: {result.stderr}"
        assert "Block Swap Challenge" in result.stdout
    except FileNotFoundError:
        pytest.fail(f"main.py not found at {main_path}")
    except subprocess.TimeoutExpired:
        pytest.fail("Process timed out")
