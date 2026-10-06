import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
from casmi_harness import packed, paths
out = os.environ.get("PACKED_DIR", packed.PACKED)
glob_ = os.environ.get("PACK_GLOB")
packed.build_packed(glob_, out); print("packed ->", out)
