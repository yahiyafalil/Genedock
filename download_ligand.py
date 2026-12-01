from pathlib import Path
import requests

data_dir = Path("data")
data_dir.mkdir(exist_ok=True)

output_file = data_dir / "gefitinib.sdf"

url = (
    "https://pubchem.ncbi.nlm.nih.gov/rest/pug/"
    "compound/cid/123631/SDF?record_type=3d"
)

response = requests.get(url, timeout=60)
response.raise_for_status()

if "M  END" not in response.text:
    raise ValueError("Downloaded file does not look like a valid SDF structure.")

output_file.write_text(response.text, encoding="utf-8")

print("Gefitinib 3D structure downloaded successfully!")
print("Saved at:", output_file)