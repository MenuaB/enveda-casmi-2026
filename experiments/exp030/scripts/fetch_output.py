"""EXP030: download only the named files of a kernel's latest output (receipt, submission) into DIR.   fetch_output.py SLUG DIR [REGEX]"""
import sys
from kaggle.api.kaggle_api_extended import KaggleApi
slug, path = sys.argv[1], sys.argv[2]
pat = sys.argv[3] if len(sys.argv) > 3 else r"^(exp017_receipt\.json|submission\.csv|exp030_n1c_receipt\.json)$"
a = KaggleApi(); a.authenticate()
tok = None
while True:
    files, tok = a.kernels_output(slug, path=path, file_pattern=pat, page_size=200, page_token=tok)
    if not tok:
        break
print("done", slug, path)
