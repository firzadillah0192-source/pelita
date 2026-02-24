
import requests
import json
import sys

# Hardcoded Page ID from user
PAGE_ID = "24c5d7e2a3db808eb95be7ae3d75563b"

def fetch_page(page_id):
    clean_id = page_id.replace('-', '')
    url = f"https://notion-api.splitbee.io/v1/page/{clean_id}"
    print(f"Fetching: {url}")
    
    try:
        response = requests.get(url)
        response.raise_for_status()
        data = response.json()
        
        # Look for image blocks
        for block_id, block in data.items():
            value = block.get('value', {})
            if value.get('type') == 'image':
                print(f"\nFOUND IMAGE BLOCK: {block_id}")
                
                # Print key properties to inspect structure
                props = value.get('properties', {})
                fmt = value.get('format', {})
                
                print("Properties source:", props.get('source'))
                print("Format display_source:", fmt.get('display_source'))
                print("-" * 40)
                # print(json.dumps(block, indent=2))
                
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    fetch_page(PAGE_ID)
