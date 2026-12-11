"""SQL files are now canonical version-controlled source, never overwritten."""
from pathlib import Path
if __name__=="__main__":
    paths=sorted((Path(__file__).resolve().parents[2]/"sql").glob("*/*.sql"))
    if len(paths)!=5: raise RuntimeError("Expected five canonical SQL files")
    print("Canonical SQL files ready:", *paths, sep="\n")
