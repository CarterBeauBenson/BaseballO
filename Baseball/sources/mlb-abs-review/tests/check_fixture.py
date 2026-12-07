"""Focused local RV2 RML/SHACL and optional retained-game correspondence check.

Writes only a temporary directory. Does not acquire, promote or submit work.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from rdflib import Graph
from pyshacl import validate

MODULE = Path(__file__).resolve().parents[1]
ROOT = MODULE.parents[1]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--raw', type=Path, default=MODULE/'schema/one-record.synthetic.json')
    parser.add_argument('--game-rdf', type=Path)
    args = parser.parse_args()
    context, census = module('abs_fixture_context', MODULE/'mapping/prepare-context.py').prepare(args.raw.read_bytes(), '822773')
    runtime = Path.home()/'AppData/Local/BaseballO/runtimes'
    java = next(runtime.glob('jdk-21*/bin/java.exe'))
    mapper = next(runtime.glob('rmlmapper-8.1.0/*all.jar'))
    with tempfile.TemporaryDirectory(prefix='baseball-abs-fixture-') as temporary:
        work = Path(temporary)
        (work/'abs-review-context.json').write_text(json.dumps(context), encoding='utf-8')
        shutil.copyfile(MODULE/'mapping/mlb-abs-review.rml.ttl', work/'mapping.ttl')
        result = subprocess.run([str(java), '-Xmx384m', '-jar', str(mapper), '-m', 'mapping.ttl',
            '-o', 'output.ttl', '-s', 'turtle', '-b', 'https://baseballontology.org/mapping/mlb-abs-review', '--strict'],
            cwd=work, capture_output=True, text=True, timeout=90)
        if result.returncode:
            raise RuntimeError(result.stdout+result.stderr)
        print('RML completed', flush=True)
        graph = Graph().parse(work/'output.ttl', format='turtle')
        conforms, _, report = validate(graph, shacl_graph=Graph().parse(MODULE/'shacl/authoritative.ttl', format='turtle'),
            inference='none', advanced=True)
        if not conforms:
            raise AssertionError(report)
        print('Source SHACL conforms', flush=True)
        output = dict(selectedReviews=census['selectedReviewCount'], triples=len(graph), shaclConforms=True)
        if args.game_rdf:
            products = module('abs_fixture_products', ROOT/'serving/review_products.py')
            abs_graph = 'https://w3id.org/baseball/graph/event/mlb-abs-review/822773/'+census['sourceSha256']
            game_graph = 'https://w3id.org/baseball/graph/game/822773'
            with (work/'fixture.nq').open('w', encoding='utf-8') as quads:
                for line in graph.serialize(format='nt').splitlines():
                    if line.strip(): quads.write(line.rsplit('.',1)[0]+'<'+abs_graph+'> .\n')
                with args.game_rdf.open(encoding='utf-8-sig') as game:
                    for line in game:
                        if line.strip(): quads.write(line.rsplit('.',1)[0]+'<'+game_graph+'> .\n')
            query = products.query(abs_graph, game_graph, 'https://baseballontology.org/data/game/822773')
            (work/'query.rq').write_text(query, encoding='utf-8')
            jena = next(runtime.glob('apache-jena-fuseki-*/fuseki-server.jar'))
            result = subprocess.run([str(java), '-Xmx384m', '-cp', str(jena), 'arq.arq',
                '--data', str(work/'fixture.nq'), '--query', str(work/'query.rq'), '--results=JSON'],
                capture_output=True, text=True, timeout=90)
            if result.returncode: raise RuntimeError(result.stdout+result.stderr)
            rows = json.loads(result.stdout)['results']['bindings']
            projected = products.project(census, rows, game_graph, abs_graph)
            output.update(correspondence=projected, rows=[{k:v['value'] for k,v in row.items()} for row in rows])
            if not projected['complete']:
                print(json.dumps(output, indent=2))
                raise AssertionError('Retained-game correspondence incomplete')
        print(json.dumps(output, indent=2))


if __name__ == '__main__':
    main()
