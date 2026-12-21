import json
import pytest
from app.converter import (
    convert_csv_to_json,
    convert_json_to_csv,
)


# CSV -> JSON
def test_csv_to_json():
    csv_data = "name,age\nIvan,20\nOlena,25".encode("utf-8")
    result = convert_csv_to_json(csv_data)
    data = json.loads(result)
    assert data == [{"name": "Ivan", "age": "20"}, {"name": "Olena", "age": "25"},]

def test_csv_to_json_with_ukrainian_text():
    csv_data = "ім'я,місто\nОлена,Київ".encode("utf-8")
    result = convert_csv_to_json(csv_data)
    data = json.loads(result)
    assert data[0]["ім'я"] == "Олена"
    assert data[0]["місто"] == "Київ"

def test_csv_to_json_invalid_headers():
    csv_data = "name,name\nIvan,20".encode("utf-8")
    with pytest.raises(ValueError):
        convert_csv_to_json(csv_data)

def test_csv_to_json_invalid_row():
    csv_data = "name,age\nIvan".encode("utf-8")
    with pytest.raises(ValueError):
        convert_csv_to_json(csv_data)

def test_csv_to_json_empty_file():
    csv_data = b""
    with pytest.raises(ValueError):
        convert_csv_to_json(csv_data)


# JSON -> CSV
def test_json_to_csv():
    json_data = json.dumps([{"name": "Ivan", "age": 20}, {"name": "Olena", "age": 25},]).encode("utf-8")
    result = convert_json_to_csv(json_data)
    assert "name,age" in result
    assert "Ivan,20" in result
    assert "Olena,25" in result

def test_json_to_csv_with_ukrainian_text():
    json_data = json.dumps([{"ім'я": "Олена", "місто": "Київ"}], ensure_ascii=False).encode("utf-8")
    result = convert_json_to_csv(json_data)
    assert "Олена" in result
    assert "Київ" in result

def test_json_to_csv_invalid_json():
    json_data = b"{invalid json}"
    with pytest.raises(ValueError):
        convert_json_to_csv(json_data)

def test_json_to_csv_not_array():
    json_data = b'{"name": "Ivan"}'
    with pytest.raises(ValueError):
        convert_json_to_csv(json_data)

def test_json_to_csv_inconsistent_keys():
    json_data = json.dumps([{"name": "Ivan", "age": 20}, {"name": "Olena", "city": "Kyiv"},]).encode("utf-8")
    with pytest.raises(ValueError):
        convert_json_to_csv(json_data)

def test_json_to_csv_empty_array():
    json_data = b"[]"
    with pytest.raises(ValueError):
        convert_json_to_csv(json_data)
