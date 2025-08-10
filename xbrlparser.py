from ixbrlparse import IXBRL
import json
import requests
import io
import warnings
import time

warnings.filterwarnings("ignore")

def add_spaces_to_camel_case(s):
    return ''.join(' ' + i if i.isupper() else i for i in s).strip()

def fetch_ixbrl(url: str) -> IXBRL:
    headers = {
        'User-Agent': 'Ugochukwu (ugo@benjamincole.com.ng)',  # Replace with your actual info
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Referer': 'https://www.sec.gov/',
        'Connection': 'keep-alive',
    }
    
    # Rate limit delay
    time.sleep(0.1)
    
    try:
        response = requests.get(url, headers=headers, allow_redirects=True, timeout=10)
        response.raise_for_status()
        xbrl_object = io.BytesIO(response.content)
        ixbrl = IXBRL(xbrl_object)
        return ixbrl
    except requests.exceptions.RequestException as e:
        raise Exception(f"Failed to fetch the iXBRL document: {str(e)}. Make sure the URL is accessible and you have the right permissions.\nCheck your header information.")
    except Exception as e:
        raise Exception(f"Error processing iXBRL document: {str(e)}")

def extract_data_from_ixbrl(ixbrl_object):
    extracted_data = {}

    for item in ixbrl_object.nonnumeric:
        extracted_data[add_spaces_to_camel_case(item.name)] = item.value

    for item in ixbrl_object.numeric:
        extracted_data[add_spaces_to_camel_case(item.name)] = {
            "value": item.value,
            "unit": item.unit
        }

    extracted_text = json.dumps(extracted_data, indent=4)

    return extracted_text

def chunk_json(data, max_chunk_size=1000):
    """
    Chunk a JSON object into smaller pieces based on the number of keys.
    Args:
        data (dict): The JSON data to chunk.
        max_chunk_size (int): Maximum number of keys per chunk.
    Returns:
        list: A list of smaller JSON chunks.
    """
    chunks = []
    current_chunk = {}
    for i, (key, value) in enumerate(data.items()):
        current_chunk[key] = value
        if (i + 1) % max_chunk_size == 0:
            chunks.append(current_chunk)
            current_chunk = {}
    if current_chunk:  # Add the remaining keys
        chunks.append(current_chunk)
    return chunks

def write_financial_data(url):
    """
    Fetch and process the iXBRL document, then write the data to 'reader.txt' in chunks.
    """
    ixbrl_object = fetch_ixbrl(url=url)
    extracted_data = extract_data_from_ixbrl(ixbrl_object)
    json_data = json.loads(extracted_data)

    # Chunk the JSON data
    chunks = chunk_json(json_data)

    # Write each chunk to a separate file or append to 'reader.txt'
    with open('reader.txt', 'w') as file:
        for chunk in chunks:
            file.write(json.dumps(chunk, indent=4) + "\n---CHUNK-END---\n")

# url = "https://www.sec.gov/Archives/edgar/data/320193/000032019321000105/aapl-20210925.htm"
# write_financial_data(url=url)