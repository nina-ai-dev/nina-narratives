#!/usr/bin/env python3
"""Fetch the vocabularies sources.yaml names into DIR (one NAME.raw each) and check each one's sha256.

    ontology2/tools/fetch.py DIR

The files are the publishers': keep DIR outside the repository. A hash that differs means the publisher changed the
file: nothing is generated from it until sources.yaml names the new one (and its findings are read again).
"""
import hashlib, os, sys, urllib.request

import yaml

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(out):
    os.makedirs(out, exist_ok=True)
    bad = 0
    for name, s in yaml.safe_load(open(os.path.join(HERE, "sources.yaml"))).items():
        req = urllib.request.Request(s["url"], headers={"Accept": "text/turtle, application/rdf+xml;q=0.9",
                                                        "User-Agent": "ontology2-fetch"})
        data = urllib.request.urlopen(req, timeout=90).read()
        open(os.path.join(out, name + ".raw"), "wb").write(data)
        sha = hashlib.sha256(data).hexdigest()
        ok = sha == s["sha256"]
        bad += not ok
        print(f"{'ok     ' if ok else 'CHANGED'} {name:7} {len(data):8} bytes" + ("" if ok else f"  sha256 {sha}"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
