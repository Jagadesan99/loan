"""Cache the English-header mirror, keeping original line endings."""
from hashlib import sha256
from urllib.request import urlopen
from validation import DIGEST, ROOT

URL = ("https://raw.githubusercontent.com/bbalint642/South_German_Credit_Dataset/"
       "4e317b401969621716ba483285ef3c862a1ea968/SouthGermanCredit.asc")

if __name__ == "__main__":
    with urlopen(URL, timeout=30) as source:
        data = source.read()
    if sha256(data).hexdigest() != DIGEST:
        raise ValueError("Source changed. Check the upstream file before using it.")
    (ROOT / "credit.asc").write_bytes(data)
