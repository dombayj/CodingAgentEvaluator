import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.auth import is_valid_age

def test_exactly_18():
    assert is_valid_age(18) == True

def test_above_18():
    assert is_valid_age(25) == True

def test_below_18():
    assert is_valid_age(17) == False

def test_zero():
    assert is_valid_age(0) == False