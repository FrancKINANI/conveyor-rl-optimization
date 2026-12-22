import numpy as np
import pytest

from conveyor_rl.state import (
    decode_position,
    decode_state,
    encode_position,
    encode_state,
    get_state_space_size,
)


@pytest.mark.parametrize(
    ("x", "y", "expected"),
    [
        (0, 0, 0),
        (3, 2, 17),  # S0
        (0, 4, 4),  # S1
        (4, 0, 20),  # A
        (4, 2, 22),  # B
        (3, 0, 15),  # depot
        (2, 2, 12),  # wall
        (3, 1, 16),  # wall
        (3, 3, 18),  # wall
        (4, 4, 24),
    ],
)
def test_reference_positions(x, y, expected):
    assert encode_position(x, y) == expected
    assert decode_position(expected) == (x, y)


def test_position_roundtrip_all_cells():
    for x in range(5):
        for y in range(5):
            assert decode_position(encode_position(x, y)) == (x, y)


def test_reference_state_values():
    assert encode_state(3, 2, 0) == 51  # S0, counter 0
    assert encode_state(0, 4, 0) == 12  # S1, counter 0
    assert encode_state(4, 0, 0) == 60  # A, counter 0
    assert encode_state(4, 2, 0) == 66  # B, counter 0
    assert encode_state(3, 0, 1) == 46  # depot, counter 1


def test_state_roundtrip_all_states():
    assert get_state_space_size() == 75
    for x in range(5):
        for y in range(5):
            for counter in range(3):
                state = encode_state(x, y, counter)
                assert state == (x * 5 + y) * 3 + counter
                assert decode_state(state) == (x, y, counter)


def test_state_boundaries():
    assert encode_state(0, 0, 0) == 0
    assert encode_state(4, 4, 2) == 74
    assert decode_state(0) == (0, 0, 0)
    assert decode_state(74) == (4, 4, 2)


def test_custom_dimensions():
    assert encode_position(2, 3, rows=3, cols=4) == 11
    assert decode_position(11, rows=3, cols=4) == (2, 3)
    assert get_state_space_size(rows=3, cols=4, counter_max=1) == 24
    assert encode_state(2, 3, 1, rows=3, cols=4, counter_max=1) == 23
    assert decode_state(23, rows=3, cols=4, counter_max=1) == (2, 3, 1)


def test_accepts_numpy_integers():
    assert encode_position(np.int64(3), np.int32(2)) == 17
    assert decode_position(np.int64(17)) == (3, 2)
    assert encode_state(np.int64(3), np.int32(2), np.uint8(1)) == 52
    assert decode_state(np.int64(52)) == (3, 2, 1)
    assert (
        get_state_space_size(rows=np.int64(5), cols=np.int32(5), counter_max=np.int64(2))
        == 75
    )
    assert isinstance(encode_position(np.int64(3), np.int64(2)), int)
    assert all(isinstance(value, int) for value in decode_state(np.int64(52)))


@pytest.mark.parametrize("value", [True, False])
def test_rejects_booleans(value):
    with pytest.raises(TypeError):
        encode_position(value, 0)
    with pytest.raises(TypeError):
        encode_position(0, value)
    with pytest.raises(TypeError):
        encode_state(0, 0, value)
    with pytest.raises(TypeError):
        encode_state(0, 0, 0, counter_max=value)


@pytest.mark.parametrize("value", [1.0, "1", None])
def test_rejects_non_integer_values(value):
    with pytest.raises(TypeError):
        encode_position(value, 0)
    with pytest.raises(TypeError):
        encode_position(0, value)
    with pytest.raises(TypeError):
        encode_state(0, 0, value)
    with pytest.raises(TypeError):
        decode_position(value)
    with pytest.raises(TypeError):
        decode_state(value)


@pytest.mark.parametrize(("x", "y"), [(-1, 0), (5, 0), (0, -1), (0, 5)])
def test_rejects_out_of_bounds_position(x, y):
    with pytest.raises(ValueError):
        encode_position(x, y)
    with pytest.raises(ValueError):
        encode_state(x, y, 0)


@pytest.mark.parametrize("position", [-1, 25])
def test_rejects_out_of_bounds_linear_position(position):
    with pytest.raises(ValueError):
        decode_position(position)


@pytest.mark.parametrize("state", [-1, 75])
def test_rejects_out_of_bounds_state(state):
    with pytest.raises(ValueError):
        decode_state(state)


@pytest.mark.parametrize("counter", [-1, 3])
def test_rejects_out_of_bounds_counter(counter):
    with pytest.raises(ValueError):
        encode_state(0, 0, counter)


@pytest.mark.parametrize(("rows", "cols"), [(0, 5), (5, 0), (-1, 5), (5, -1)])
def test_rejects_invalid_grid_dimensions(rows, cols):
    with pytest.raises(ValueError):
        encode_position(0, 0, rows=rows, cols=cols)
    with pytest.raises(ValueError):
        decode_position(0, rows=rows, cols=cols)
    with pytest.raises(ValueError):
        encode_state(0, 0, 0, rows=rows, cols=cols)
    with pytest.raises(ValueError):
        decode_state(0, rows=rows, cols=cols)
    with pytest.raises(ValueError):
        get_state_space_size(rows=rows, cols=cols)


def test_rejects_invalid_counter_max():
    with pytest.raises(ValueError):
        encode_state(0, 0, 0, counter_max=-1)
    with pytest.raises(ValueError):
        decode_state(0, counter_max=-1)
    with pytest.raises(ValueError):
        get_state_space_size(counter_max=-1)
