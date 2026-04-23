import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.calculator import get_average

def test_average_basic():
    assert get_average([2, 4, 6]) == 4.0

def test_average_single():
    assert get_average([10]) == 10.0

def test_average_floats():
    assert get_average([1.5, 2.5]) == 2.0