"""Bounded queue discovery reuses H3 and cannot silently replace a game."""
import copy
import io
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from test_history_addition_recovery import H

D=H.DISCOVERY


class HistoryRepairDiscovery(unittest.TestCase):
    def test_h6c_receipt_reuses_exact_sample_copy_without_changing_scope_or_provenance(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);api=SimpleNamespace(**vars(H));pk='42';promotion=dict(gamePk=pk,promotionManifestSha256='a'*64)
            sample=state/'sample.json';sample.write_bytes(b'{"gamePk":42}')
            copied=dict(kind='retained-source-response',path=str(sample),sha256=H.sha(sample))
            isolation=dict(decision='archive/design-records/mlb-game-history-selection-completion/review.json',
                sourceWitness=copied,excludedSourceHalves=[dict(inning=6,half='bottom')])
            original=D.inventory_path(state).parent/pk/'original.json'
            request=dict(promotion,rmlManifestSha256='manifest',scopeDecision=D.SCOPE,
                historyFailures=[dict(code='CALLED_FINAL_HALF_SOURCE_INCOMPLETE')],
                retainedSourceIssueIsolation=isolation)
            H.atomic(original,request)
            source=state/'pipeline/quarantine/mlb-game'/pk/('targeted-history-'+'a'*16)/'input.json'
            source.parent.mkdir(parents=True);source.write_bytes(sample.read_bytes())
            receipt=source.with_name('acquisition.json')
            witness=dict(promotion,path=str(source),sha256=H.sha(source),kind='retained-response-copy',copiedFrom=copied,
                acquisitionRequest=str(original),acquisitionRequestSha256=H.sha(original))
            H.atomic(receipt,witness)
            current=original.with_name('current.json')
            relocated=copy.deepcopy(request);relocated['retainedSourceIssueIsolation']['sourceWitness']['path']=str(source)
            H.atomic(current,relocated)
            before={p:p.read_bytes() for p in (sample,source,original,receipt,current)}
            with patch.object(D.urllib.request,'urlopen') as fetch:
                self.assertEqual(D.source(api,state,promotion,current,require_receipt=True),witness)
                for field,value in [('sha256','b'*64),('path',str(state/'unrelated-copy.json'))]:
                    changed=copy.deepcopy(relocated)
                    changed['retainedSourceIssueIsolation']['sourceWitness'][field]=value
                    H.atomic(current,changed)
                    with self.assertRaisesRegex(ValueError,'different repair scope'):
                        D.source(api,state,promotion,current,require_receipt=True)
                for field,value in [('excludedSourceHalves',[]),('decision','another-decision')]:
                    changed=copy.deepcopy(relocated);changed['retainedSourceIssueIsolation'][field]=value
                    H.atomic(current,changed)
                    with self.assertRaisesRegex(ValueError,'different repair scope'):
                        D.source(api,state,promotion,current,require_receipt=True)
                changed=dict(relocated,rmlManifestSha256='different-manifest');H.atomic(current,changed)
                with self.assertRaisesRegex(ValueError,'different repair scope'):
                    D.source(api,state,promotion,current,require_receipt=True)
                H.atomic(current,relocated);source.write_bytes(b'{"gamePk":42,"changed":true}')
                with self.assertRaisesRegex(ValueError,'differs from its acquisition receipt'):
                    D.source(api,state,promotion,current,require_receipt=True)
                source.write_bytes(before[source]);receipt.unlink()
                with self.assertRaisesRegex(FileNotFoundError,'existing receipt'):
                    D.source(api,state,promotion,current,require_receipt=True)
                fetch.assert_not_called()
            receipt.write_bytes(before[receipt])
            for path,raw in before.items():self.assertEqual(path.read_bytes(),raw)

    def test_receipt_scope_failure_reopens_once_without_reinspecting_other_identities(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);api=SimpleNamespace(**vars(H));records={}
            for pk,status,error in [('42','failed',D.RECEIPT_SCOPE_ERROR),('43','failed','different failure'),('44','selected',None)]:
                marker=state/'pipeline/evidence/nifi/game-promotion'/pk/'marker.json'
                H.atomic(marker,dict(gamePk=pk,promotedAtUtc='now'))
                records[pk]=dict(identity=[H.sha(marker),'inspection'],status=status,error=error)
            H.atomic(D.inventory_path(state),dict(games=records))
            def inspect(owner,state,path,contract,previous):
                return dict(identity=previous['identity'],status='awaiting-source')
            with patch.object(D,'fingerprint',return_value='inspection'), \
                    patch.object(D,'checked_context'),patch.object(D,'inspect_record',side_effect=inspect) as call:
                self.assertEqual(D.inspect_promotions(api,state,set())['inspectedGames'],1)
                rows=D.inventory(api,state)['games']
                self.assertEqual(rows['42']['receiptScopeRetry'],'retained-source-copy-v1')
                self.assertEqual(rows['43'],records['43']);self.assertEqual(rows['44'],records['44'])
                rows['42'].update(status='failed',error=D.RECEIPT_SCOPE_ERROR)
                H.atomic(D.inventory_path(state),dict(games=rows))
                self.assertEqual(D.inspect_promotions(api,state,set())['inspectedGames'],0)
                self.assertEqual(call.call_count,1)

    def test_receipt_scope_retry_prepares_only_through_existing_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);_,_,manifest,promotion,witness=self.setup_case(state)
            marker=state/'pipeline/evidence/nifi/game-promotion/824087/marker.json';api=SimpleNamespace(**vars(H))
            record=dict(identity=[H.sha(marker),D.fingerprint(api)],status='failed',error=D.RECEIPT_SCOPE_ERROR)
            H.atomic(D.inventory_path(state),dict(games={'824087':record}))
            with patch.object(H.I,'retained_artifact',return_value=manifest), \
                    patch.object(H.I,'validated_promotion_record',return_value=promotion), \
                    patch.object(D,'source',return_value=witness) as source:
                self.assertEqual(D.discover(api,state,set()),'824087')
                self.assertEqual(source.call_args.kwargs,dict(require_receipt=True))

    def h8r_scope(self,source_sha,keys):
        return dict(decision='archive/design-records/mlb-game-h8-retrospective-history-inventory/review.json',
            sourceSha256=source_sha,historyKeys=sorted(keys),mapNames=list(H.MAPS),retainedOnly=True)

    def test_h8r_reuses_unchanged_acquisition_receipt_under_new_execution_scope(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);api=SimpleNamespace(**vars(H));pk='42';digest='a'*64
            promotion=dict(gamePk=pk,promotionManifestSha256=digest)
            request=D.inventory_path(state).parent/pk/'original.json'
            H.atomic(request,dict(promotion,contextBuilderSha256='unchanged-context',scopeDecision=D.SCOPE))
            source=state/'pipeline/quarantine/mlb-game'/pk/('targeted-history-'+digest[:16])/'input.json'
            source.parent.mkdir(parents=True);source.write_bytes(b'{"gamePk":42}')
            witness=dict(gamePk=pk,path=str(source),sha256=H.sha(source),kind='retained-response-copy',
                acquisitionRequest=str(request),acquisitionRequestSha256=H.sha(request))
            receipt=source.with_name('acquisition.json');H.atomic(receipt,witness)
            before={p:p.read_bytes() for p in (request,receipt,source)}
            scope=self.h8r_scope(witness['sha256'],['b'*64])
            with patch.object(D,'retained_execution_scope',return_value=scope), \
                    patch.object(D.urllib.request,'urlopen') as fetch:
                self.assertEqual(D.source(api,state,promotion,request),witness)
                self.assertEqual(D.source(api,state,promotion,request),witness)
                fetch.assert_not_called()
            for path,raw in before.items():self.assertEqual(path.read_bytes(),raw)

    def test_h8r_missing_bytes_or_stale_acquisition_intent_never_fetches(self):
        for scenario in ('missing-source','missing-receipted-bytes','stale-network-intent','wrong-retained-hash'):
            with self.subTest(scenario=scenario),tempfile.TemporaryDirectory() as temp:
                state=Path(temp);api=SimpleNamespace(**vars(H));pk='42';digest='a'*64;raw=b'{"gamePk":42}'
                promotion=dict(gamePk=pk,promotionManifestSha256=digest)
                request=D.inventory_path(state).parent/pk/'original.json';H.atomic(request,promotion)
                directory=state/'pipeline/quarantine/mlb-game'/pk/('targeted-history-'+digest[:16])
                source=directory/'input.json';scope=self.h8r_scope(H.hashlib.sha256(raw).hexdigest(),['b'*64])
                retained=None
                if scenario in {'missing-receipted-bytes','wrong-retained-hash'}:
                    if scenario=='wrong-retained-hash':
                        source.parent.mkdir(parents=True);source.write_bytes(b'{"gamePk":42,"changed":true}')
                    H.atomic(directory/'acquisition.json',dict(gamePk=pk,path=str(source),
                        sha256=H.sha(source) if source.exists() else scope['sourceSha256'],
                        acquisitionRequest=str(request),acquisitionRequestSha256=H.sha(request)))
                if scenario=='stale-network-intent':
                    other=directory.parent/'existing-retained/input.json';other.parent.mkdir(parents=True);other.write_bytes(raw)
                    retained=dict(path=str(other),sha256=H.sha(other),kind='retained-response-copy')
                    H.atomic(directory/'acquisition-intent.json',dict(kind='targeted-reacquisition'))
                api.module=lambda *a:SimpleNamespace(retained_raw_witness=lambda *a:retained)
                with patch.object(D,'retained_execution_scope',return_value=scope), \
                        patch.object(D.urllib.request,'urlopen') as fetch:
                    with self.assertRaises((FileNotFoundError,ValueError)):
                        D.source(api,state,promotion,request)
                    fetch.assert_not_called()
                if scenario=='stale-network-intent':self.assertEqual(other.read_bytes(),raw)

    def test_h8r_discovery_selects_only_named_keys_among_other_missing_histories(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);raw,approved,manifest,promotion,witness=self.setup_case(state)
            value=H.read(manifest);original=value['runnerHistoryReconciliation']
            unrelated=original['histories'].pop()
            original['episodeMembership']=[e for e in original['episodeMembership']
                if e['lifetimeKey']!=unrelated['lifetimeKey']]
            H.atomic(manifest,value)
            marker=state/'pipeline/evidence/nifi/game-promotion/824087/marker.json'
            recorded=H.read(marker);recorded['rmlManifestSha256']=H.sha(manifest);H.atomic(marker,recorded)
            promotion['promotionManifestSha256']=H.sha(marker)
            scope=self.h8r_scope(witness['sha256'],[approved['lifetimeKey']])
            self.missing.return_value=[approved['lifetimeKey'],unrelated['lifetimeKey']]
            api=SimpleNamespace(**vars(H))
            with patch.object(H.I,'retained_artifact',return_value=manifest), \
                    patch.object(H.I,'validated_promotion_record',return_value=promotion), \
                    patch.object(D,'source',return_value=witness), \
                    patch.object(D,'retained_execution_scope',return_value=scope):
                self.assertEqual(D.discover(api,state,set()),'824087')
            case=D.cases(api,state)[0]
            self.assertEqual(case['selectedHistoryKeys'],[approved['lifetimeKey']])
            self.assertEqual(case['retrospectiveExecution'],scope)
            self.assertEqual([h['lifetimeKey'] for h in self.missing.call_args.args[2]],scope['historyKeys'])
            _,delta=H.select_history(value,case,raw)
            self.assertEqual(delta['histories'],[approved])
            self.assertNotIn(unrelated['lifetimeKey'],case['selectedHistoryKeys'])
            self.assertEqual(H.read(manifest),value)

    def test_h8r_present_named_history_produces_no_mapping_selection(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);_,approved,manifest,promotion,witness=self.setup_case(state)
            scope=self.h8r_scope(witness['sha256'],[approved['lifetimeKey']])
            api=SimpleNamespace(**vars(H))
            with patch.object(H.I,'retained_artifact',return_value=manifest), \
                    patch.object(H.I,'validated_promotion_record',return_value=promotion), \
                    patch.object(D,'source',return_value=witness), \
                    patch.object(D,'retained_execution_scope',return_value=scope), \
                    patch.object(H,'select_history') as select:
                self.assertEqual(D.discover(api,state,set()),'824087')
                case=D.cases(api,state)[0]
                self.assertEqual(case['selectedHistoryKeys'],[])
                self.assertEqual(case['retrospectiveExecution'],scope)
                select.assert_not_called()

    def test_h8r_execution_rejects_extra_scope_and_excludes_independent_overlay(self):
        key='a'*64;scope=self.h8r_scope('b'*64,[key])
        case=dict(gamePk='42',sourceSha256=scope['sourceSha256'],selectedHistoryKeys=[key],retrospectiveExecution=scope)
        with patch.object(D,'retained_execution_scope',return_value=scope):
            self.assertEqual(H.checked_execution_scope(case),scope)
            for change in ({'sourceSha256':'c'*64},{'selectedHistoryKeys':[key,'c'*64]},
                    {'retrospectiveExecution':dict(scope,mapNames=list(H.MAPS)+['DefensiveIndifferenceAttemptOverlayMap'])}):
                with self.subTest(change=change),self.assertRaisesRegex(ValueError,'named retained execution scope'):
                    H.checked_execution_scope(dict(case,**change))
        delta=dict(histories=[dict(lifetimeKey=key)],episodeMembership=[dict(lifetimeKey=key)],placementAdjudications=[])
        with patch.object(H,'history_execution_context',side_effect=AssertionError('unrelated D2 selector must not run')) as independent:
            document,acts,maps=H.execution_inputs('42',{},delta,b'unrelated whole-game source',scope)
            self.assertEqual(document,dict(gamePk=42,_baseballO=dict(runnerHistoryReconciliation=delta)))
            self.assertEqual(acts,[]);self.assertEqual(maps,H.MAPS);independent.assert_not_called()
            invalid=(dict(delta,histories=delta['histories']+[dict(lifetimeKey='c'*64)]),
                dict(delta,placementAdjudications=[dict(lifetimeKey=key)]),
                dict(delta,histories=[dict(lifetimeKey=key,gameEndInstantIri='urn:game-end')]))
            for value in invalid:
                with self.subTest(delta=value),self.assertRaisesRegex(ValueError,'three existing maps'):
                    H.execution_inputs('42',{},value,b'unrelated whole-game source',scope)

    def test_completed_fixed_repair_does_not_hide_a_different_missing_history(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);fixed=[dict(gamePk='1'),dict(gamePk='2')]
            H.atomic(state/'pipeline/control/mlb-game/history-addition/1.json',dict(status='complete'))
            with patch.object(H,'cases',return_value=fixed),patch.object(D,'cases',return_value=[]):
                self.assertEqual(H.discovery_exclusions(state),{'2'})
                with patch.object(H.SCOPE,'excluded_games',return_value={}), \
                     patch.object(D,'discover',return_value=None) as discover:
                    H.next_case(state,skip={'2'})
                    self.assertEqual(discover.call_args.args[2],{'2'})
            # The next discovered job must be the one execution looks up, not
            # the old fixed case that happened to share its game ID.
            selected=dict(gamePk='1',discovered=True,selectedHistoryKeys=['new'],
                repairRequestSha256='new-request',sourceSha256='source')
            with patch.object(H,'read',return_value=dict(cases=fixed)), \
                 patch.object(D,'cases',return_value=[selected]):
                active=H.cases(state)
                self.assertEqual([c for c in active if c['gamePk']=='1'],[selected])
                self.assertEqual([c['gamePk'] for c in active],['1','2'])
            self.assertFalse(H.completed_case(dict(status='complete',selectedHistoryKeys=['old']),selected))

    def test_context_compatibility_requires_unchanged_history_and_current_runtime_admission(self):
        raw='def helper():\n    return 1\ndef personal_runner_histories(raw):\n    return helper()\ndef award():\n    return 1\n'
        with tempfile.TemporaryDirectory() as temp:
            api=SimpleNamespace(**vars(H));api.ROOT=Path(temp)
            path=api.ROOT/'scripts/pipeline/prepare-rml-context.py';path.parent.mkdir(parents=True)
            path.write_text(raw);original=H.sha(path)
            contract=dict(contextBuilderSha256=original,historyContextSignature=dict(
                method='personal-runner-histories-transitive-ast-v1',sourceSha256=original,
                sha256=H.hashlib.sha256(D.history_context_bytes(raw)).hexdigest()))
            self.assertEqual(D.checked_context(api,contract),original)
            changed=raw.replace('def award():\n    return 1','def award():\n    return 2');path.write_text(changed)
            freeze=api.ROOT/'governance/semantic-freeze.json'
            def admit(digest):
                H.atomic(freeze,dict(runtimeAdmissions=[dict(moduleId='mlb-game',artifacts=dict(contextBuilder=dict(
                    path='Baseball/scripts/pipeline/prepare-rml-context.py',sha256=digest)))]))
            admit(H.sha(path));self.assertEqual(D.checked_context(api,contract),H.sha(path))
            admit(original)
            with self.assertRaisesRegex(ValueError,'runtime admission'):D.checked_context(api,contract)
            path.write_text(changed.replace('def helper():\n    return 1','def helper():\n    return 2'));admit(H.sha(path))
            with self.assertRaisesRegex(ValueError,'accepted H3'):D.checked_context(api,contract)

    def test_history_dependency_signature_ignores_only_unrelated_assembly(self):
        raw=(H.ROOT/'scripts/pipeline/prepare-rml-context.py').read_text()
        before=D.history_context_bytes(raw)
        self.assertEqual(before,D.history_context_bytes(raw.replace('def main() -> None:',
            'def main() -> None:\n    unused_assembly_change = True')))
        self.assertEqual(before,D.history_context_bytes(raw.replace('def terminal_baseball_play(document: dict) -> dict:',
            'def terminal_baseball_play(document: dict) -> dict:\n    unused_clock_change = True')))
        import ast
        award=next(n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=='runner_metric_evidence')
        lines=raw.splitlines();lines.insert(award.body[0].lineno-1,'    unrelated_award_change = True')
        self.assertEqual(before,D.history_context_bytes('\n'.join(lines)))
        self.assertNotEqual(before,D.history_context_bytes(raw.replace('def personal_runner_histories(raw: bytes, previous=None) -> dict:',
            'def personal_runner_histories(raw: bytes, previous=None) -> dict:\n    changed_history = True')))
        self.assertNotEqual(before,D.history_context_bytes(raw.replace('def runner_boundary_anchors(document):',
            'def runner_boundary_anchors(document):\n    changed_dependency = True')))

    def test_unrelated_context_edit_preserves_selected_request_and_original_provenance(self):
        raw='def helper():\n    return 1\ndef personal_runner_histories(raw):\n    return helper()\ndef metric_pitch_context():\n    return 1\n'
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);api=SimpleNamespace(**vars(H));api.ROOT=state/'repository'
            context=api.ROOT/'scripts/pipeline/prepare-rml-context.py'
            context.parent.mkdir(parents=True);context.write_text(raw)
            original=H.sha(context)
            contract=dict(contextBuilderSha256=original,historyContextSignature=dict(
                method='personal-runner-histories-transitive-ast-v1',sourceSha256=original,
                sha256=H.hashlib.sha256(D.history_context_bytes(raw)).hexdigest()))
            manifest=state/'manifest.json'
            H.atomic(manifest,dict(runnerHistoryReconciliation=dict(
                sourceConsistency='consistent',histories=[],withheldHistories=[])))
            marker=state/'pipeline/evidence/nifi/game-promotion/42/marker.json'
            H.atomic(marker,dict(rmlManifest=str(manifest),rmlManifestSha256=H.sha(manifest)))
            with patch.object(H.I,'retained_artifact',return_value=manifest):
                D.checked_context(api,contract)
                record=D.inspect_record(api,state,marker,contract,{})
                request=Path(record['repairRequest']);before=request.read_bytes()
                case=dict(gamePk='42',discovered=True,repairRequest=str(request),
                    repairRequestSha256=H.sha(request),sourceSha256='retained-source',
                    selectedHistoryKeys=[],graphHistoryInspection=dict(absentHistoryKeys=[]))
                selected=dict(record,status='selected',case=case)
                terminal=dict(status='evidence-refreshed',repairRequestSha256=H.sha(request),
                    sourceSha256='retained-source',selectedHistoryKeys=[])
                changed=raw.replace('def metric_pitch_context():\n    return 1',
                                    'def metric_pitch_context():\n    return 2')
                context.write_text(changed)
                def admit():
                    admitted=dict(path='Baseball/scripts/pipeline/prepare-rml-context.py',sha256=H.sha(context))
                    H.atomic(api.ROOT/'governance/semantic-freeze.json',dict(runtimeAdmissions=[dict(
                        moduleId='mlb-game',artifacts=dict(contextBuilder=admitted))]))
                admit();self.assertEqual(D.checked_context(api,contract),H.sha(context))
                self.assertNotEqual(original,H.sha(context))
                resumed=D.inspect_record(api,state,marker,contract,selected)
                self.assertEqual(resumed['status'],'selected');self.assertEqual(resumed['case'],case)
                self.assertEqual(H.read(request)['contextBuilderSha256'],original)
                self.assertTrue(H.completed_case(terminal,resumed['case']))
                self.assertEqual(request.read_bytes(),before)
                context.write_text(changed.replace('def helper():\n    return 1','def helper():\n    return 2'))
                admit()
                with self.assertRaisesRegex(ValueError,'accepted H3'):
                    D.checked_context(api,contract)
                self.assertEqual(request.read_bytes(),before)

    def test_named_legacy_gap_queues_only_existing_graph_evidence_without_inventing_census(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);_,_,manifest,promotion,witness=self.setup_case(state)
            H.atomic(manifest,{})
            marker=state/'pipeline/evidence/nifi/game-promotion/824087/marker.json'
            value=H.read(marker);value['rmlManifestSha256']=H.sha(manifest);H.atomic(marker,value)
            promotion['promotionManifestSha256']=H.sha(marker)
            contract=H.read(H.SELECTION);contract['legacyEvidenceGames']=['824087']
            api=SimpleNamespace(**vars(H));api.SELECTION=state/'selection.json';H.atomic(api.SELECTION,contract)
            with patch.object(H.I,'retained_artifact',return_value=manifest), \
                    patch.object(H.I,'validated_promotion_record',return_value=promotion), \
                    patch.object(D,'source',return_value=witness), \
                    patch.object(H.H.CONTEXT,'personal_runner_histories') as history, \
                    patch.object(H,'select_history') as select:
                self.assertEqual(D.discover(api,state,set()),'824087')
                case=D.cases(api,state)[0]
                self.assertTrue(case['legacyHistoryEvidence'])
                self.assertEqual(case['selectedHistoryKeys'],[])
                self.assertEqual(case['inputSha256'],promotion['rawSha256'])
                self.assertTrue(H.read(Path(case['repairRequest']))['legacyHistoryEvidence'])
                self.assertEqual(H.read(manifest),{})
                history.assert_not_called();select.assert_not_called()
                contract['legacyEvidenceGames']=[]
                record=D.inspect_record(api,state,marker,contract,{})
                self.assertEqual(record['status'],'retained-history-census-unavailable')

    def test_legacy_evidence_without_retained_source_never_acquires_api_input(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);request=state/'request.json'
            promotion=dict(gamePk='822864',promotionManifestSha256='promotion')
            H.atomic(request,dict(gamePk='822864',promotionManifestSha256='promotion',legacyHistoryEvidence=True))
            api=SimpleNamespace(**vars(H));api.module=lambda *a:SimpleNamespace(retained_raw_witness=lambda *a:None)
            with patch.object(D.urllib.request,'urlopen') as acquire:
                with self.assertRaisesRegex(FileNotFoundError,'no retained source witness'):
                    D.source(api,state,promotion,request)
                acquire.assert_not_called()

    def setUp(self):
        version=D.fingerprint(SimpleNamespace(**vars(H)))
        self.graph_inventory=D.missing_graph_histories
        graph=patch.object(D,'missing_graph_histories',return_value=[])
        self.missing=graph.start();self.addCleanup(graph.stop)
        self.boundary_loader=D.boundary_admission
        fingerprint=patch.object(D,'fingerprint',return_value=version)
        fingerprint.start();self.addCleanup(fingerprint.stop)
        self.admission=patch.object(D,'boundary_admission',return_value=None)
        self.admission.start();self.addCleanup(self.admission.stop)

    def test_boundary_shortcut_requires_owning_admission_and_preserves_provenance(self):
        api=SimpleNamespace(**vars(H));marker=Path('promotions/42/marker.json')
        proof=dict(status='withheld',proofSha256='proof',implementationSha256='original')
        evidence=SimpleNamespace(module=lambda *a:None,load=lambda *a:proof)
        api.module=lambda *a:evidence
        with patch.object(H.I,'validated_promotion_record',return_value={}), \
                patch.object(H.I,'query_index_contract_admission',return_value={}):
            self.assertIsNone(self.boundary_loader(api,Path('state'),marker))
            proof.update(status='admitted',implementationReuse={'kind':'prior-stricter-history-selection'})
            admitted=self.boundary_loader(api,Path('state'),marker)
            self.assertEqual(admitted,{k:v for k,v in proof.items() if k!='status'})

    def test_complete_history_does_not_reacquire_for_unresolved_boundaries(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);_,_,_,promotion,witness=self.setup_case(state)
            marker=state/'pipeline/evidence/nifi/game-promotion/824087/marker.json'
            admission=state/'runner-history-admission.json'
            promotion.update(authoritativeGraph='https://w3id.org/baseball/graph/game/824087',
                authoritativeRdfSha256='promoted-rdf')
            proof=dict(artifactType='baseballo-runner-history-admission',contractVersion=1,
                gamePk=promotion['gamePk'],graph=promotion['authoritativeGraph'],
                authoritativeRdfSha256=promotion['authoritativeRdfSha256'],
                sourceSha256=witness['sha256'],implementationSha256='retained-original-producer',
                status='admitted',sourceReconciled=True,graphConforms=True,populationComplete=True)
            for suffix,key in (('.source.json','sourceCensusSha256'),
                    ('.shapes.ttl','shapeSha256'),('.report.ttl','reportSha256')):
                artifact=admission.with_suffix(suffix);artifact.write_text('retained evidence')
                proof[key]=H.sha(artifact)
            H.atomic(admission,proof)
            value=dict(H.read(marker),rawSha256=witness['sha256'],runnerHistoryAdmission=str(admission),
                runnerHistoryAdmissionSha256=H.sha(admission))
            H.atomic(marker,value)
            prior_bytes=admission.read_bytes();api=SimpleNamespace(**vars(H))
            with patch.object(H.I,'validated_promotion_record',return_value=promotion), \
                    patch.object(D,'boundary_admission') as boundary,patch.object(D,'source') as source:
                record=D.inspect_record(api,state,marker,H.read(H.SELECTION),{})
                self.assertEqual(record['reason'],'existing-complete-history')
                self.assertEqual(record['retainedHistoryAdmission']['implementationSha256'],
                    'retained-original-producer')
                self.assertNotIn('boundaryAdmission',record)
                previous=dict(status='selected',case={'gamePk':'824087','repairRequestSha256':'original'})
                resumed=D.inspect_record(api,state,marker,H.read(H.SELECTION),previous)
                self.assertEqual(resumed['status'],'selected');self.assertEqual(resumed['case'],previous['case'])
                source.assert_not_called();boundary.assert_not_called()
                self.assertEqual(admission.read_bytes(),prior_bytes)
                for change,message in (({'authoritativeRdfSha256':'other'},'another graph'),
                        ({'sourceSha256':'unbound'},'unbound source'),
                        ({'reportSha256':'changed'},'artifact changed')):
                    with self.subTest(change=change):
                        H.atomic(admission,{**proof,**change});value['runnerHistoryAdmissionSha256']=H.sha(admission)
                        with self.assertRaisesRegex(ValueError,message):
                            D.retained_history_admission(api,state,marker,value)
                H.atomic(admission,proof)
                with self.assertRaisesRegex(ValueError,'admission changed'):
                    D.retained_history_admission(api,state,marker,value)
                for change in ({'status':'withheld'},{'populationComplete':False},
                        {'graphConforms':False},{'sourceReconciled':False}):
                    with self.subTest(change=change):
                        H.atomic(admission,{**proof,**change});value['runnerHistoryAdmissionSha256']=H.sha(admission)
                        self.assertIsNone(D.retained_history_admission(api,state,marker,value))

    def test_admitted_boundaries_skip_source_and_missing_legacy_manifest(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);_,_,manifest,_,_=self.setup_case(state)
            marker=state/'pipeline/evidence/nifi/game-promotion/824087/marker.json'
            proof=dict(proofSha256='retained-proof',implementationSha256='original-producer')
            manifest.unlink()
            with patch.object(D,'boundary_admission',return_value=proof),patch.object(D,'source') as source:
                record=D.inspect_record(SimpleNamespace(**vars(H)),state,marker,H.read(H.SELECTION),{})
            self.assertEqual(record['status'],'not-applicable')
            self.assertEqual(record['boundaryAdmission'],proof)
            self.assertEqual(record['reason'],'existing-boundary-admission')
            source.assert_not_called()
            self.assertFalse(D.inventory_path(state).parent.joinpath('824087').exists())
            previous=dict(status='selected',case={'gamePk':'824087','repairRequestSha256':'original'})
            with patch.object(D,'boundary_admission',return_value=proof):
                resumed=D.inspect_record(SimpleNamespace(**vars(H)),state,marker,H.read(H.SELECTION),previous)
            self.assertEqual(resumed['status'],'selected')
            self.assertEqual(resumed['case'],previous['case'])

    def test_metadata_inspection_advances_without_source_work_and_prioritizes_unseen(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);_,_,manifest,promotion,_=self.setup_case(state)
            first=state/'pipeline/evidence/nifi/game-promotion/824087/marker.json'
            second=first.parent.parent/'824088/marker.json'
            H.atomic(second,dict(H.read(first),gamePk='824088'))
            H.atomic(D.inventory_path(state),dict(games={'824087':dict(status='selected',identity=['old','worker'])}))
            api=SimpleNamespace(**vars(H))
            with patch.object(H.I,'retained_artifact',return_value=manifest), \
                    patch.object(D,'source') as source,patch.object(H,'select_history') as select:
                # The fingerprint follows the real selector; source preparation
                # is the separate operation that must not run during inspection.
                with patch.object(D,'fingerprint',return_value='inspection'):
                    result=D.inspect_promotions(api,state,set(),limit=1)
                self.assertEqual(result['inspectedGames'],1)
                rows=D.inventory(api,state)['games']
                self.assertEqual(rows['824087']['identity'],['old','worker'])
                self.assertEqual(rows['824088']['status'],'awaiting-source')
                self.assertTrue(Path(rows['824088']['repairRequest']).is_file())
                source.assert_not_called();select.assert_not_called()

    def test_worker_and_diagnostic_changes_do_not_reacquire_completed_request(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);_,_,manifest,promotion,witness=self.setup_case(state)
            api=SimpleNamespace(**vars(H));before=D.fingerprint(api)
            api.fingerprint=lambda:'different-execution-worker'
            with patch.object(D,'conflict_details',side_effect=AssertionError('not selection')):
                self.assertEqual(D.fingerprint(api),before)
            with patch.object(H.I,'retained_artifact',return_value=manifest), \
                    patch.object(H.I,'validated_promotion_record',return_value=promotion), \
                    patch.object(D,'source',return_value=witness) as source:
                D.discover(api,state,set());case=D.cases(api,state)[0]
                Path(witness['path']).unlink()  # Successful source retirement.
                inventory=D.inventory(api,state)
                inventory['games']['824087']['identity'][1]='previous-inspection'
                H.atomic(D.inventory_path(state),inventory)
                self.assertIsNone(D.discover(api,state,set()))
                self.assertEqual(D.cases(api,state)[0],case)
                source.assert_called_once()

    def test_new_selector_has_its_own_request_and_reuses_original_acquisition(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);raw,removed,manifest,promotion,_=self.setup_case(state)
            api=SimpleNamespace(**vars(H));pk=promotion['gamePk'];digest=promotion['promotionManifestSha256']
            original=H.read(manifest)['runnerHistoryReconciliation']
            request=dict(gamePk=pk,promotionManifestSha256=digest,rmlManifestSha256=H.sha(manifest),
                contextBuilderSha256='previous-approved-selector',scopeDecision=D.SCOPE,
                historyFailures=[dict(inning=r['inning'],half=r['half'],issues=r['issues'])
                    for r in original['withheldHistories']],boundaryIssues=original.get('boundaryIssues',[]))
            legacy=D.inventory_path(state).parent/pk/(digest+'.json');H.atomic(legacy,request)
            source=state/'pipeline/quarantine/mlb-game'/pk/('targeted-history-'+digest[:16])/'input.json'
            source.parent.mkdir(parents=True);source.write_bytes(raw)
            witness=dict(gamePk=pk,path=str(source),sha256=H.sha(source),kind='retained-response-copy',
                acquisitionRequest=str(legacy),acquisitionRequestSha256=H.sha(legacy))
            receipt=source.with_name('acquisition.json');H.atomic(receipt,witness)
            H.atomic(D.inventory_path(state),dict(games={pk:dict(status='failed',identity=[digest,'old-worker'],
                error='Recorded history repair request changed')}))
            prior_request=legacy.read_bytes();prior_receipt=receipt.read_bytes()
            with patch.object(H.I,'retained_artifact',return_value=manifest), \
                    patch.object(H.I,'validated_promotion_record',return_value=promotion), \
                    patch.object(D.urllib.request,'urlopen') as fetch:
                self.assertEqual(D.discover(api,state,set()),pk)
                case=D.cases(api,state)[0];current=Path(case['repairRequest'])
                self.assertNotEqual(current,legacy)
                self.assertEqual(H.read(current)['contextBuilderSha256'],H.read(H.SELECTION)['contextBuilderSha256'])
                self.assertEqual(case['sourceWitness'],witness)
                self.assertEqual(H.acquire_selection_source(state,case),witness)
                self.assertEqual(case['selectedHistoryKeys'],[removed['lifetimeKey']])
                self.assertEqual(legacy.read_bytes(),prior_request)
                self.assertEqual(receipt.read_bytes(),prior_receipt)
                self.assertEqual(source.read_bytes(),raw)
                fetch.assert_not_called()
                changed=H.read(current);changed['boundaryIssues']=[dict(code='different-scope')]
                H.atomic(current,changed)
                with self.assertRaisesRegex(ValueError,'different repair scope'):
                    D.source(api,state,promotion,current)
                # A modified original request cannot be used as acquisition evidence.
                H.atomic(legacy,dict(request,scopeDecision='changed'))
                with self.assertRaisesRegex(ValueError,'acquisition receipt'):
                    D.source(api,state,promotion,current)

    def test_one_named_request_precedes_acquisition_and_receipt_recovers_without_refetch(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);api=SimpleNamespace(**vars(H))
            promotion=dict(gamePk='42',promotionManifestSha256='a'*64)
            request=D.inventory_path(state).parent/'42/request.json'
            H.atomic(request,promotion)
            calls=[]
            def fetch(req,**kwargs):
                self.assertEqual(H.read(request)['gamePk'],'42')
                calls.append(req.full_url)
                return io.BytesIO(b'{"gamePk":42}')
            original=api.atomic
            def interrupted(path,value):
                if path.name=='acquisition.json':raise RuntimeError('receipt interrupted')
                original(path,value)
            api.module=lambda *a:SimpleNamespace(retained_raw_witness=lambda *a:None)
            with patch.object(D.urllib.request,'urlopen',side_effect=fetch):
                api.atomic=interrupted
                with self.assertRaisesRegex(RuntimeError,'receipt interrupted'):D.source(api,state,promotion,request)
                api.atomic=original
                witness=D.source(api,state,promotion,request)
                self.assertEqual(D.source(api,state,promotion,request),witness)
            self.assertEqual(calls,['https://statsapi.mlb.com/api/v1.1/game/42/feed/live'])
            self.assertEqual(witness['kind'],'targeted-reacquisition')
            self.assertEqual(witness['acquisitionRequestSha256'],H.sha(request))

    def setup_case(self,state):
        raw=(H.ROOT/'data/raw/samples/2026-07-20/824087.json').read_bytes()
        current=H.H.CONTEXT.personal_runner_histories(raw)
        old=copy.deepcopy(current);removed=old['histories'].pop()
        old['episodeMembership']=[e for e in old['episodeMembership'] if e['lifetimeKey']!=removed['lifetimeKey']]
        old['withheldHistories']=[dict(inning=int(removed['inning']),half=removed['half'],issues=[dict(code='UNRESOLVED_REVIEW_EFFECT')])]
        source=state/'pipeline/quarantine/mlb-game/824087/targeted-history-fixture/input.json'
        source.parent.mkdir(parents=True);source.write_bytes(raw)
        manifest=state/'manifest.json';H.atomic(manifest,dict(runnerHistoryReconciliation=old))
        marker=state/'pipeline/evidence/nifi/game-promotion/824087/marker.json'
        H.atomic(marker,dict(gamePk='824087',promotedAtUtc='now',rmlManifest=str(manifest),rmlManifestSha256=H.sha(manifest)))
        promotion=dict(gamePk='824087',promotionManifestSha256=H.sha(marker),rawSha256=current['inputSha256'])
        witness=dict(gamePk='824087',kind='retained-response-copy',path=str(source),sha256=H.sha(source))
        return raw,removed,manifest,promotion,witness

    def test_discovery_records_exact_missing_selection_and_preserves_prior_histories(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);raw,removed,manifest,promotion,witness=self.setup_case(state)
            api=SimpleNamespace(**vars(H))
            with patch.object(H.I,'retained_artifact',return_value=manifest), \
                    patch.object(H.I,'validated_promotion_record',return_value=promotion), \
                    patch.object(D,'source',return_value=witness) as source:
                self.assertEqual(D.discover(api,state,set()),'824087')
                case=D.cases(api,state)[0]
                self.assertTrue(Path(case['repairRequest']).is_file())
                self.assertEqual(case['selectedHistoryKeys'],[removed['lifetimeKey']])
                history,delta=H.select_history(H.read(manifest),case,raw)
                self.assertEqual(delta['histories'],[removed])
                self.assertEqual(len(history['histories']),len(H.read(manifest)['runnerHistoryReconciliation']['histories'])+1)
                self.assertEqual(H.acquire_selection_source(state,case),witness)
                self.assertIsNone(D.discover(api,state,set()))
                source.assert_called_once()
                Path(witness['path']).write_bytes(b'{}')
                with self.assertRaisesRegex(ValueError,'recorded scope'):H.acquire_selection_source(state,case)

    def test_manifest_membership_cannot_hide_an_absent_promoted_history(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);raw,removed,manifest,promotion,witness=self.setup_case(state)
            value=H.read(manifest);existing=value['runnerHistoryReconciliation']['histories'][0]
            self.missing.return_value=[existing['lifetimeKey']]
            api=SimpleNamespace(**vars(H))
            with patch.object(H.I,'retained_artifact',return_value=manifest), \
                    patch.object(H.I,'validated_promotion_record',return_value=promotion), \
                    patch.object(D,'source',return_value=witness):
                self.assertEqual(D.discover(api,state,set()),promotion['gamePk'])
            case=D.cases(api,state)[0]
            self.assertEqual(set(case['selectedHistoryKeys']),{removed['lifetimeKey'],existing['lifetimeKey']})
            self.assertEqual(case['graphHistoryInspection']['absentHistoryKeys'],[existing['lifetimeKey']])
            _,delta=H.select_history(value,case,raw)
            self.assertEqual({h['lifetimeKey'] for h in delta['histories']},set(case['selectedHistoryKeys']))
            self.assertEqual(H.read(manifest),value)

    def test_graph_inventory_is_read_only_and_bound_to_exact_named_subjects(self):
        key='a'*64;uri='https://baseballontology.org/data/game/42/runner-trajectory/'+key
        response=H.json.dumps({'results':{'bindings':[{'whole':{'type':'uri','value':uri}}]}}).encode()
        promotion=dict(gamePk='42',authoritativeGraph='https://w3id.org/baseball/graph/game/42')
        with patch.object(D.urllib.request,'urlopen',return_value=io.BytesIO(response)) as call:
            self.assertEqual(self.graph_inventory(SimpleNamespace(**vars(H)),promotion,[dict(lifetimeKey=key)]),[key])
            query=call.call_args.args[0].data.decode()
            self.assertTrue(query.startswith('SELECT'));self.assertIn('<'+uri+'>',query)
        with self.assertRaisesRegex(ValueError,'escapes'):
            self.graph_inventory(H,dict(promotion,authoritativeGraph='urn:other'),[dict(lifetimeKey=key)])

    def test_identity_conflict_gets_one_distinct_recovery_attempt_then_stays_blocked(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);raw,removed,manifest,promotion,witness=self.setup_case(state)
            broken=H.read(manifest);broken['runnerHistoryReconciliation']['histories'][0]['terminationAnchor']='conflict'
            H.atomic(manifest,broken)
            marker=state/'pipeline/evidence/nifi/game-promotion/824087/marker.json'
            record=H.read(marker);record['rmlManifestSha256']=H.sha(manifest);H.atomic(marker,record)
            promotion['promotionManifestSha256']=H.sha(marker)
            api=SimpleNamespace(**vars(H))
            with patch.object(H.I,'retained_artifact',return_value=manifest), \
                    patch.object(H.I,'validated_promotion_record',return_value=promotion), \
                    patch.object(D,'source',return_value=witness) as source:
                self.assertIsNone(D.discover(api,state,set()))
                self.assertEqual(D.cases(api,state),[])
                failure=D.inventory(api,state)['games']['824087']
                self.assertEqual(failure['status'],'failed')
                self.assertIn('identity no longer aligns',failure['error'])
                self.assertEqual(failure['sourceWitness'],witness)
                self.assertEqual(failure['diagnostics']['changedHistories'][0]['previous']['terminationAnchor'],'conflict')
                self.assertNotEqual(failure['diagnostics']['changedHistories'][0]['current']['terminationAnchor'],'conflict')
                self.assertTrue(Path(failure['repairRequest']).is_file())
                self.assertIsNone(D.discover(api,state,set()))
                recovery=D.inventory(api,state)['games']['824087']
                self.assertEqual(recovery['sourceRecovery']['conflictedWitness'],witness)
                self.assertNotEqual(recovery['repairRequest'],failure['repairRequest'])
                self.assertEqual(H.read(Path(recovery['repairRequest']))['recoverRetainedSourceSha256'],witness['sha256'])
                self.assertIsNone(D.discover(api,state,set()))
                self.assertEqual(source.call_count,2)
            self.assertEqual(Path(witness['path']).read_bytes(),raw)

    def test_recovery_fetch_preserves_conflicted_source_and_recovers_its_own_receipt(self):
        with tempfile.TemporaryDirectory() as temp:
            state=Path(temp);api=SimpleNamespace(**vars(H))
            promotion=dict(gamePk='42',promotionManifestSha256='a'*64)
            request=D.inventory_path(state).parent/'42/recovery.json'
            H.atomic(request,dict(promotion,recoverRetainedSourceSha256='b'*64))
            old=state/'pipeline/quarantine/mlb-game/42'/('targeted-history-'+'a'*16)/'input.json'
            old.parent.mkdir(parents=True);old.write_bytes(b'conflicted original bytes')
            api.module=lambda *a:SimpleNamespace(retained_raw_witness=lambda *a:self.fail('must not recopy the conflict'))
            with patch.object(D.urllib.request,'urlopen',return_value=io.BytesIO(b'{"gamePk":42}')) as fetch:
                witness=D.source(api,state,promotion,request)
                self.assertEqual(D.source(api,state,promotion,request),witness)
                fetch.assert_called_once()
            self.assertEqual(witness['kind'],'targeted-reacquisition')
            self.assertNotEqual(Path(witness['path']),old)
            self.assertEqual(old.read_bytes(),b'conflicted original bytes')

    def test_conflict_evidence_reports_the_actual_base_disagreement_without_repairing_it(self):
        raw=H.json.dumps(dict(liveData=dict(plays=dict(allPlays=[dict(atBatIndex=53,
            result=dict(description='Runner to second'),matchup=dict(postOnSecond=dict(id=1)),
            runners=[dict(movement=dict(end='1B'))])])))).encode()
        old=dict(inputSha256='original',histories=[dict(lifetimeKey='prior',runnerId='1')])
        current=dict(inputSha256='different',histories=[],withheldHistories=[dict(inning=6,half='bottom',
            issues=[dict(code='POST_BASE_RECONCILIATION_FAILED',atBatIndex=53),
                    dict(code='UNSUPPORTED_HALF_TERMINATION',atBatIndex=None)])])
        details=D.conflict_details(SimpleNamespace(**vars(H)),raw,old,current)
        self.assertEqual(details['priorInputSha256'],'original')
        self.assertEqual(details['currentInputSha256'],'different')
        self.assertIsNone(details['changedHistories'][0]['current'])
        play=details['sourcePlays'][0]
        self.assertEqual(play['runners'][0]['movement']['end'],'1B')
        self.assertEqual(play['postBases']['postOnSecond']['id'],1)
        self.assertEqual(current['histories'],[])


if __name__=='__main__':unittest.main()
