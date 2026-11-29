"""python -m src.chromadb.cli ingest
   python -m src.chromadb.cli search "texto" [--genre "Science Fiction"] [--year-from 2000] [--source review]
   python -m src.chromadb.cli ask "pregunta" [--genre ...]
   python -m src.chromadb.cli get ID | delete ID"""
import argparse
import json

from . import ingest as ing
from . import search as se


def main():
    p = argparse.ArgumentParser()
    p.add_argument("cmd", choices=["ingest", "search", "ask", "get", "delete"])
    p.add_argument("arg", nargs="?")
    p.add_argument("--source", choices=["plot", "review"], default="plot")
    p.add_argument("--genre")
    p.add_argument("--year-from", type=int)
    p.add_argument("--year-to", type=int)
    a = p.parse_args()
    out = lambda o: print(json.dumps(o, ensure_ascii=False, indent=2))
    if a.cmd == "ingest":
        out(ing.ingest_all())
    elif a.cmd == "search":
        out(se.search_plots(a.arg, genre=a.genre, year_from=a.year_from, year_to=a.year_to)
            if a.source == "plot" else se.search_reviews(a.arg))
    elif a.cmd == "ask":
        out(se.ask(a.arg, source=a.source, genre=a.genre))
    elif a.cmd == "get":
        out(ing.get_plot(a.arg))
    elif a.cmd == "delete":
        ing.delete_plot(a.arg)
        print("eliminado", a.arg)


if __name__ == "__main__":
    main()
