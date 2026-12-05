"""A2 scopes retained source selection, map slices and additive retries."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from pyshacl import validate
from rdflib import Graph, Literal, Namespace, RDF, URIRef

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location('a2_test', ROOT/'sources/mlb-game/pipeline/targeted-offensive-attribution-addition.py')
A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)
BASE = Namespace('https://baseballontology.org/')
OBO = Namespace('http://purl.obolibrary.org/obo/')
CCO = Namespace('https://www.commoncoreontologies.org/')


def binding(row):
    result = dict(kind='runner_movement', resolution=row['resolution'], entity=row['resolution'],
        act=row['act'], episode=row['episode'], runner=row['player'], plateAppearance=row['pa'],
        record=row['act'].replace('/runner-act/movement/', '/runner-record/'),
        hasSafeType=str(row['outcome']=='SafeProcess').lower(),
        hasOutType=str(row['outcome']=='OutProcess').lower(), hasRunType=str(row['outcome']=='RunProcess').lower())
    if row['origin']: result['originCode'] = row['origin']
    if row['destination']: result['destinationCode'] = row['destination']
    return result


class AttributionSelection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (ROOT/'data/raw/samples/2026-07-18/824169.json').read_bytes()
        cls.pk = '824169'; cls.census = A.R.P.R.census(cls.raw, cls.pk)
        cls.pa = cls.census['game']+'/plate-appearance/9'
        cls.case = dict(gamePk=cls.pk, plateAppearances=[cls.pa],
                        movements=[binding(r) for r in cls.census['resolutions'] if r['pa']==cls.pa])

    def test_exact_award_uses_unchanged_selector_and_only_requested_existing_rows(self):
        selected = A.select(self.raw, self.pk, self.case)
        self.assertEqual(selected['secondaryErrors'], [])
        self.assertEqual([(p['atBatIndex'], len(p['awardAdvances'])) for p in selected['awards']], [('9', 1)])
        self.assertEqual(len(selected['referents']), 1)
        self.assertEqual(A.select(self.raw, self.pk, dict(self.case, plateAppearances=[])), None)
        self.assertEqual(self.raw, (ROOT/'data/raw/samples/2026-07-18/824169.json').read_bytes())

    def test_existing_conflicting_incomplete_referents_do_not_authorize_an_award(self):
        for field, value in [('runner', 'other'), ('act', 'other'), ('destinationCode', '2B'),
                             ('record', 'other'), ('hasSafeType', 'false'), ('awardRule', 'other')]:
            case = copy.deepcopy(self.case); case['movements'][0][field] = value
            self.assertIsNone(A.select(self.raw, self.pk, case), field)
        case = copy.deepcopy(self.case); case['movements'] = []
        self.assertIsNone(A.select(self.raw, self.pk, case))

    def test_existing_complete_award_is_not_rediscovered_but_partial_one_is(self):
        selected = A.select(self.raw, self.pk, self.case)
        rule = selected['awards'][0]['awardAdvances'][0]['ruleIri']
        case = copy.deepcopy(self.case); case['movements'][0]['award'] = self.pa+'/result'
        self.assertIsNotNone(A.select(self.raw, self.pk, case))
        case['movements'][0]['awardRule'] = rule
        self.assertIsNone(A.select(self.raw, self.pk, case))

    def test_other_season_and_training_are_outside_scope(self):
        for field, value in [('type', 'S'), ('season', '2025')]:
            document = json.loads(self.raw); document['gameData']['game'][field] = value
            with self.assertRaisesRegex(ValueError, '2026 regular-season'):
                A.select(json.dumps(document).encode(), self.pk, self.case)

    def test_secondary_error_conflict_is_not_overwritten(self):
        resolution = self.case['movements'][0]['resolution']
        error = dict(resolution=resolution, error='urn:error', judgment='urn:judgment', decision='urn:decision', record='urn:record')
        case = copy.deepcopy(self.case); case['movements'][0]['award'] = self.pa+'/result'
        case['movements'][0]['awardRule'] = A.select(self.raw, self.pk, self.case)['awards'][0]['awardAdvances'][0]['ruleIri']
        with patch.object(A.SCORING, 'select', return_value=dict(secondaryErrors=[error])):
            self.assertEqual(A.select(self.raw, self.pk, case)['secondaryErrors'], [error])
            case['movements'][0]['secondaryError'] = 'urn:conflicting-error'
            self.assertIsNone(A.select(self.raw, self.pk, case))

    def test_minimal_slices_keep_existing_source_shapes_and_no_full_game_maps(self):
        selected = A.select(self.raw, self.pk, self.case)
        witnesses = A.W.read(ROOT/'archive/design-records/mlb-game-secondary-error-attribution/evidence.json')['witnesses']
        witness = witnesses[0]; play = copy.deepcopy(witness['play']); play['atBatIndex'] = witness['atBatIndex']
        errors = A.SCORING.S.secondary_errors(play, self.pk, True)
        self.assertTrue(errors); selected['secondaryErrors'] = errors
        sys.path.insert(0, str(ROOT/'tests'))
        from test_rmlmapper_iterator_compatibility import installed_tools
        java, mapper = installed_tools()
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary); mapping = directory/'addition.rml.ttl'; context = directory/'game-context.json'
            A.execution_inputs(self.raw, self.pk, selected, context, mapping)
            rml = Namespace('http://semweb.mmlab.be/ns/rml#'); rr = Namespace('http://www.w3.org/ns/r2rml#')
            sliced = Graph().parse(mapping)
            names = {str(n).rsplit('#', 1)[-1] for n in sliced.subjects(RDF.type, rr.TriplesMap)}
            self.assertEqual(names, set(A.ERROR_MAPS+A.AWARD_MAPS))
            self.assertEqual(set(sliced.objects(None, rml.source)), {Literal('game-context.json')})
            document = A.W.read(context)
            self.assertEqual(set(document['_baseballO']), {'secondaryErrors'})
            self.assertEqual(len(document['liveData']['plays']['allPlays']), 1)
            self.assertFalse((directory/'game.json').exists())
            output = directory/'addition.ttl'
            result = subprocess.run([str(java), '-Xmx256m', '-jar', str(mapper), '-m', str(mapping),
                '-o', str(output), '-s', 'turtle', '-b', 'https://baseballontology.org/mapping/mlb-direct', '--strict'],
                cwd=directory, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=60)
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
            graph = Graph().parse(output)
        # Existing referents are required, rather than invented by these slices.
        row = selected['referents'][0]; act, pa, runner, resolution = [URIRef(row[k]) for k in ('act', 'pa', 'player', 'resolution')]
        for triple in [(act, RDF.type, BASE.BaserunningAct), (act, OBO.BFO_0000132, pa),
            (act, OBO.BFO_0000057, runner), (resolution, RDF.type, BASE.SafeProcess),
            (resolution, OBO.BFO_0000132, pa), (resolution, OBO.BFO_0000062, act),
            (URIRef(str(act).replace('/runner-act/movement/', '/runner-record/')), RDF.type, BASE.BaseballEventRecord),
            (runner, RDF.type, CCO.ont00001262), (URIRef(str(pa)+'/result'), RDF.type, BASE.WalkProcess),
            (URIRef(str(pa)+'/result'), OBO.BFO_0000132, pa)]: graph.add(triple)
        for row in errors:
            graph.add((URIRef(row['resolution']), RDF.type, BASE.RunnerResolutionProcess))
            if row.get('contactPlay'): graph.add((URIRef(row['contactPlay']), RDF.type, BASE.BattedBallPlayProcess))
        shape = Graph().parse(data=A.shapes(self.pk, selected), format='turtle')
        conforms, _, report = validate(graph, shacl_graph=shape, advanced=True)
        self.assertTrue(conforms, report)
        broken = Graph()+graph; broken.remove((act, OBO.BFO_0000057, runner))
        self.assertFalse(validate(broken, shacl_graph=shape, advanced=True)[0])
        broken = Graph()+graph; broken.add((URIRef(errors[0]['judgment']), CCO.ont00001986, URIRef('urn:conflict')))
        self.assertFalse(validate(broken, shacl_graph=shape, advanced=True)[0])


class DiscoveryAndRetry(unittest.TestCase):
    def sql(self):
        connection = sqlite3.connect(':memory:')
        connection.executescript('''CREATE TABLE game_dimension(game_pk TEXT,graph_iri TEXT,season INTEGER,game_set TEXT);
            CREATE TABLE dashboard_player_metric(graph_iri TEXT,player TEXT,metric_id TEXT,complete INTEGER);
            CREATE TABLE metric_suite_input_state(graph_iri TEXT,family TEXT,state_json TEXT,state_sha256 TEXT);
            CREATE TABLE metric_suite_admission(graph_iri TEXT,proof_json TEXT,proof_sha256 TEXT);
            CREATE TABLE dashboard_player_admission(graph_iri TEXT,proof_json TEXT,proof_sha256 TEXT);
            CREATE TABLE dashboard_checkpoint(graph_iri TEXT,input_sha256 TEXT);
            CREATE TABLE metric_suite_evidence(graph_iri TEXT,binding_json TEXT,binding_sha256 TEXT);''')
        return connection

    def put(self, c, pk='42', *, season=2026, game_set='regular_season', metric='offensive-reach', complete=0, gaps=None):
        graph = 'urn:graph:'+pk; pa = 'urn:pa:'+pk
        state = json.dumps(dict(unresolvedPlateAppearances=[dict(player='urn:player', plateAppearance=pa,
                                                               gaps=gaps or ['UNRESOLVED_PROGRESS_ATTRIBUTION'])]))
        proof = json.dumps(dict(authoritativeRdfSha256='rdf'))
        c.execute('INSERT INTO game_dimension VALUES(?,?,?,?)', (pk, graph, season, game_set))
        c.execute('INSERT INTO dashboard_player_metric VALUES(?,?,?,?)', (graph, 'urn:player', metric, complete))
        c.execute('INSERT INTO metric_suite_input_state VALUES(?,?,?,?)', (graph, 'progress', state, hashlib.sha256(state.encode()).hexdigest()))
        c.execute('INSERT INTO metric_suite_admission VALUES(?,?,?)', (graph, proof, hashlib.sha256(proof.encode()).hexdigest()))
        c.execute('INSERT INTO dashboard_checkpoint VALUES(?,?)', (graph, 'input'))
        movement = json.dumps(dict(kind='runner_movement', plateAppearance=pa, resolution='urn:resolution'))
        c.execute('INSERT INTO metric_suite_evidence VALUES(?,?,?)', (graph, movement, hashlib.sha256(movement.encode()).hexdigest()))

    def test_discovery_is_offensive_regular_season_and_explicit_gap_only(self):
        with self.sql() as c:
            self.put(c)
            for index, options in enumerate([dict(season=2025), dict(game_set='spring_training'),
                dict(metric='defensive-execution'), dict(complete=1), dict(gaps=['MINIMUM_PARTICIPATION'])], start=43):
                self.put(c, str(index), **options)
            cases = A.candidates(c)
            self.assertEqual([r['gamePk'] for r in cases], ['42'])
            self.assertEqual(len(A.with_movements(c, cases[0])['movements']), 1)
            c.execute("UPDATE metric_suite_evidence SET binding_sha256='wrong' WHERE graph_iri='urn:graph:42'")
            with self.assertRaisesRegex(ValueError, 'hash differs'): A.with_movements(c, cases[0])

    def test_other_offensive_exclusion_dispatches_exact_award_after_binary_results_complete(self):
        source = ROOT/'data/raw/samples/2026-07-18/824169.json'
        raw = source.read_bytes(); pk = '824169'; census = A.R.P.R.census(raw, pk)
        pa = census['game']+'/plate-appearance/9'; graph = 'urn:graph:'+pk
        movement = binding(next(r for r in census['resolutions'] if r['pa'] == pa))
        with self.sql() as c, tempfile.TemporaryDirectory() as temporary:
            self.put(c, pk, metric='contribution-path-diversity')
            player = movement['runner']
            c.execute('UPDATE dashboard_player_metric SET player=? WHERE graph_iri=?', (player, graph))
            for metric in ('offensive-reach', 'hidden-help-rate'):
                c.execute('INSERT INTO dashboard_player_metric VALUES(?,?,?,1)', (graph, player, metric))
            state = json.dumps(dict(unresolvedPlateAppearances=[dict(player=player,
                plateAppearance=pa, gaps=['UNRESOLVED_PROGRESS_ATTRIBUTION'])]))
            c.execute('UPDATE metric_suite_input_state SET state_json=?,state_sha256=? WHERE graph_iri=?',
                (state, hashlib.sha256(state.encode()).hexdigest(), graph))
            text = json.dumps(movement)
            c.execute('UPDATE metric_suite_evidence SET binding_json=?,binding_sha256=? WHERE graph_iri=?',
                (text, hashlib.sha256(text.encode()).hexdigest(), graph))
            # An unrelated excluded player, a defensive result, and a PA
            # without this owner's recorded gap must not widen the selection.
            self.put(c, '43', metric='tfs')
            c.execute("UPDATE dashboard_player_metric SET player='urn:other' WHERE graph_iri='urn:graph:43'")
            self.put(c, '44', metric='resolution-depth')
            self.put(c, '45', metric='empty-game-damage', gaps=['OFFICIAL_PA_POPULATION'])
            self.assertEqual([case['gamePk'] for case in A.candidates(c)], [pk])
            with patch.object(A, 'METRICS', ('offensive-reach', 'hidden-help-rate')):
                self.assertEqual(A.candidates(c), [])
            witness = dict(kind='retained-response', path=str(source), sha256=A.W.sha(source))
            with patch.object(A, 'fingerprint', return_value='v'), \
                    patch.object(A.W.A.SCOPE, 'active', return_value=True), \
                    patch.object(A, 'latest_promotion', return_value=dict(authoritativeRdfSha256='rdf')), \
                    patch.object(A, 'retained_witnesses', return_value=[witness]), \
                    patch.object(A.W.urllib.request, 'urlopen', side_effect=AssertionError('No acquisition')):
                result = A.discover(Path(temporary), c, limit=25)
            self.assertEqual(result['gamePk'], pk)
            request = A.W.read(Path(temporary)/A.CONTROL/(pk+'.request.json'))
            self.assertEqual(request['case']['plateAppearances'], [pa])
            self.assertEqual([(p['atBatIndex'], len(p['awardAdvances']))
                for p in request['selected']['awards']], [('9', 1)])
            self.assertNotIn('recoveryScopes', request)

    def test_runner_exclusion_requires_explicit_affected_person_in_the_same_pa_gap(self):
        for possible, expected in [(['urn:runner'], ['42']), (None, []), ([], []), (['urn:other'], [])]:
            with self.subTest(possible=possible), self.sql() as c:
                self.put(c, metric='contribution-path-diversity', gaps=['COMPLETE_CONSEQUENCE_COALESCENCE'])
                c.execute("UPDATE dashboard_player_metric SET player='urn:runner'")
                value = json.loads(c.execute('SELECT state_json FROM metric_suite_input_state').fetchone()[0])
                value['unresolvedPlateAppearances'][0]['possiblePositivePlayers'] = possible
                text = json.dumps(value)
                c.execute('UPDATE metric_suite_input_state SET state_json=?,state_sha256=?',
                    (text, hashlib.sha256(text.encode()).hexdigest()))
                self.assertEqual([case['gamePk'] for case in A.candidates(c)], expected)
                if expected:
                    # Preserve actual batter identity; do not relabel the PA
                    # or convert a possible runner contribution into a score.
                    self.assertEqual(A.candidates(c)[0]['unresolved'][0]['player'], 'urn:player')

    def test_retained_original_copy_requires_prior_owner_hash_and_not_context(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary); raw = b'{"gamePk":42,"liveData":{}}'
            source = state/'pipeline/evidence/mlb-game/42/failed-stage/game.json'; source.parent.mkdir(parents=True); source.write_bytes(raw)
            marker = state/'pipeline/evidence/nifi/game-promotion/42/one.json'
            A.W.atomic(marker, dict(targetedAddition=dict(sourceWitness=dict(
                path=str(state/'pipeline/quarantine/mlb-game/42/retired/input.json'), sha256=A.W.sha(source)))))
            with patch.object(A.W.urllib.request, 'urlopen', side_effect=AssertionError('No acquisition')):
                witnesses = A.retained_witnesses(state, '42')
            self.assertEqual(len(witnesses), 1); self.assertEqual(witnesses[0]['path'], str(source))
            source.write_bytes(b'{"gamePk":42,"changed":true}')
            self.assertEqual(A.retained_witnesses(state, '42'), [])
            source.unlink(); context = source.with_name('game-context.json'); context.write_bytes(raw)
            self.assertEqual(A.retained_witnesses(state, '42'), [])

    def test_stale_sql_graph_never_reaches_selection(self):
        with self.sql() as c, tempfile.TemporaryDirectory() as temporary:
            self.put(c)
            with patch.object(A, 'fingerprint', return_value='v'), patch.object(A.W.A.SCOPE, 'active', return_value=True), \
                    patch.object(A, 'latest_promotion', return_value=dict(authoritativeRdfSha256='new-rdf')), \
                    patch.object(A, 'retained_witnesses') as sources:
                self.assertIsNone(A.discover(Path(temporary), c, limit=25))
                sources.assert_not_called()

    def test_retry_is_bounded_and_dispatches_only_additive_owner(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary); source = state/'input.json'; source.write_bytes(b'{"gamePk":42}')
            provenance = state/'prior.json'; A.W.atomic(provenance, dict(sourceSha256=A.W.sha(source)))
            witness = dict(kind='retained-response', path=str(source), sha256=A.W.sha(source),
                           provenance=dict(path=str(provenance), sha256=A.W.sha(provenance)))
            request = dict(case={'gamePk': '42'}, promotion={'same': True}, sourceWitness=witness, selected={'rows': [1]},
                           discoverySha256='discovery', implementationSha256='v')
            request['requestSha256'] = A.digest(request)
            path = state/A.CONTROL/'42.request.json'; A.W.atomic(path, request)
            with patch.object(A, 'fingerprint', return_value='v'), patch.object(A, 'latest_promotion', return_value=request['promotion']), \
                    patch.object(A.W.A.SCOPE, 'active', return_value=True), patch.object(A, 'select', return_value=request['selected']), \
                    patch.object(A.W, 'add_game', side_effect=ValueError('existing SHACL rejected')) as add:
                for count in (1, 2):
                    result = A.tick(state, '42', None, None, None)
                    self.assertEqual((result['status'], result['attempts']), ('failed', count))
                A.tick(state, '42', None, None, None); self.assertEqual(add.call_count, 2)
                repair = add.call_args.kwargs['repair']
                self.assertNotIn('removals', repair); self.assertEqual(repair['decisions'], dict(decision=A.DECISION))
                self.assertIs(repair['revalidate'], A.revalidate)
                request['discoverySha256'] = 'new-discovery'
                request['requestSha256'] = A.digest({k: v for k, v in request.items() if k != 'requestSha256'})
                A.W.atomic(path, request)
                add.side_effect = None; add.return_value = dict(status='complete', addedTriples=5)
                self.assertEqual(A.tick(state, '42', None, None, None)['attempts'], 1)
                A.tick(state, '42', None, None, None); self.assertEqual(add.call_count, 3)

    def test_modified_request_or_unaccepted_decision_never_reaches_transaction(self):
        with tempfile.TemporaryDirectory() as temporary:
            state = Path(temporary); request = dict(case={'gamePk': '42', 'plateAppearances': ['urn:original']},
                promotion={}, sourceWitness={}, selected={}, discoverySha256='discovery', implementationSha256='v')
            request['requestSha256'] = A.digest(request)
            request['case']['plateAppearances'] = ['urn:outside-original-request']
            A.W.atomic(state/A.CONTROL/'42.request.json', request)
            with patch.object(A.W, 'add_game') as add:
                result = A.tick(state, '42', None, None, None)
                self.assertEqual(result['status'], 'failed')
                self.assertIn('request contents changed', result['error']); add.assert_not_called()
            with tempfile.TemporaryDirectory() as decision_root:
                root = Path(decision_root); A.W.atomic(root/A.DECISION, dict(status='under-review'))
                with patch.object(A, 'ROOT', root), patch.object(A.W, 'add_game') as add:
                    result = A.tick(state, '42', None, None, None)
                    self.assertIn('not accepted', result['error']); add.assert_not_called()


if __name__ == '__main__': unittest.main()
