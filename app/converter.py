import csv
import json
import io

def convert_csv_to_json(file_content: bytes) -> str:
    try:
        text = file_content.decode("utf-8-sig")
        reader = csv.reader(io.StringIO(text))
        headers = next(reader, None)
        if not headers:
            raise ValueError("CSV file is empty or has no headers.")
        headers = [header.strip() for header in headers]
        if any(not header for header in headers):
            raise ValueError("CSV contains an empty column name.")
        if len(headers) != len(set(headers)):
            raise ValueError("CSV contains duplicate column names.")
        records = []
        for row_number, row in enumerate(reader, start=2):
            if not row:
                continue
            if len(row) != len(headers):
                raise ValueError(f"Invalid number of columns in row {row_number}.")
            record = dict(zip(headers, row))
            records.append(record)
        return json.dumps(records, ensure_ascii=False, indent=2)
    except UnicodeDecodeError:
        raise ValueError("CSV file must use UTF-8 encoding.")
    except csv.Error:
        raise ValueError("Invalid CSV structure.")

def convert_json_to_csv(file_content: bytes) -> str:
    try:
        text = file_content.decode("utf-8-sig")
        data = json.loads(text)
    except UnicodeDecodeError:
        raise ValueError("JSON file must use UTF-8 encoding.")
    except json.JSONDecodeError as error:
        raise ValueError(f"Invalid JSON syntax: {error.msg}.")
    if not isinstance(data, list):
        raise ValueError("JSON must contain an array of objects.")
    if not data:
        raise ValueError("JSON array must contain at least one object.")
    if not all(isinstance(item, dict) for item in data):
        raise ValueError("All JSON array elements must be objects.")
    headers = list(data[0].keys())
    if not headers:
        raise ValueError("JSON objects must contain at least one field.")
    if not all(isinstance(key, str) for key in headers):
        raise ValueError("JSON object keys must be strings.")
    expected_keys = set(headers)
    for index, item in enumerate(data, start=1):
        if set(item.keys()) != expected_keys:
            raise ValueError(f"Inconsistent object structure at index {index}.")
        for value in item.values():
            if isinstance(value, (dict, list)):
                raise ValueError("Nested JSON objects and arrays are not supported.")
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=headers, extrasaction="raise")
    writer.writeheader()
    writer.writerows(data)
    return output.getvalue()
