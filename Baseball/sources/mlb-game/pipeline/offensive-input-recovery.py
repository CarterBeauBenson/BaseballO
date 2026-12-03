"""A2R/A3R: bounded response recovery inside the existing additive owner."""
import hashlib
import json
from pathlib import Path
import urllib.request

PREFIX = 'targeted-offensive-witness-'


def immutable(owner, path, raw):
    if path.exists():
        if path.read_bytes() != raw: raise ValueError('Immutable offensive request or response changed')
        return
    owner.W.TX.atomic_bytes(path, raw)


def request_path(owner, state, request):
    return state/owner.CONTROL/'requests'/request['case']['gamePk']/(request['requestSha256']+'.json')


def save_request(owner, state, request):
    request['immutableRequest'] = True
    if request.get('recoveryScopes'): request['recoveryDecision'] = owner.CONTACT_DECISION
    request['requestSha256'] = owner.digest(request)
    raw = (json.dumps(request, sort_keys=True, indent=2)+'\n').encode()
    immutable(owner, request_path(owner, state, request), raw)
    owner.W.atomic(state/owner.CONTROL/(request['case']['gamePk']+'.request.json'), request)


def scope_key(owner, request):
    # Preserve the network budget across code/proof/SQL implementation changes.
    case = request['case']
    return owner.digest(dict(gamePk=case['gamePk'], promotion=request['promotion']['sha256'],
        plateAppearances=sorted(case['plateAppearances']),
        resolutions=sorted({r['resolution'] for r in case['movements']}),
        scopes=sorted(request['recoveryScopes'])))


def witness(owner, state, receipt):
    value = owner.W.read(receipt); source = receipt.with_name('input.json')
    original = Path(value['requestPath'])
    request_root = (state/owner.CONTROL/'requests'/value['gamePk']).resolve()
    if not original.resolve().is_relative_to(request_root): raise ValueError('Recovered request escaped its game owner')
    request = owner.W.read(original)
    if (owner.W.sha(original) != value['requestFileSha256']
            or request['requestSha256'] != value['requestSha256']
            or owner.digest({k:v for k,v in request.items() if k != 'requestSha256'}) != request['requestSha256']
            or request.get('recoveryScopes') != value['recoveryScopes']
            or request.get('recoveryDecision') != owner.CONTACT_DECISION
            or value.get('recoveryDecision') != owner.CONTACT_DECISION
            or scope_key(owner, request) != value['scopeKey']
            or value.get('path') != str(source) or not source.is_file()
            or owner.W.sha(source) != value['sha256']
            or str(owner.W.read(source).get('gamePk')) != value['gamePk']):
        raise ValueError('Recovered response or its immutable request changed')
    return dict(kind='targeted-reacquisition', gamePk=value['gamePk'], path=str(source),
        sha256=value['sha256'], recoveryScopes=value['recoveryScopes'],
        provenance=dict(path=str(receipt), sha256=owner.W.sha(receipt)))


def retained(owner, state, game_pk):
    root = state/'pipeline/quarantine/mlb-game'/game_pk
    result = []
    for path in sorted(root.glob(PREFIX+'*/acquisition.json')):
        if path.with_name('retirement.json').is_file():
            retired(owner, path)
        else: result.append(witness(owner, state, path))
    return result


def retired(owner, receipt):
    retirement = owner.W.read(receipt.with_name('retirement.json'))
    promotion = Path(retirement['promotionEvidence'])
    if (owner.W.sha(promotion) != retirement['promotionSha256']
            or owner.W.sha(receipt) != retirement['acquisitionSha256']):
        raise ValueError('Offensive input retirement evidence changed')
    return retirement


def acquire(owner, state, request):
    """Record before GET, retain actual bytes, and never refetch valid input."""
    pk = request['case']['gamePk']; key = scope_key(owner, request)
    directory = state/'pipeline/quarantine/mlb-game'/pk/(PREFIX+key[:20])
    source, receipt, intent = [directory/name for name in ('input.json','acquisition.json','acquisition-intent.json')]
    if receipt.with_name('retirement.json').is_file():
        retired(owner, receipt)
        raise ValueError('This response was already promoted and retired; no reacquisition')
    if receipt.is_file(): return witness(owner, state, receipt)
    original = request_path(owner, state, request)
    if owner.W.read(original) != request: raise ValueError('Recovery requires its immutable scoped request')
    if intent.is_file():
        origin = owner.W.read(intent)
        if origin['scopeKey'] != key: raise ValueError('Recovery intent belongs to another scope')
    else:
        origin = dict(gamePk=pk, scopeKey=key, recoveryScopes=request['recoveryScopes'],
            recoveryDecision=request['recoveryDecision'],
            requestPath=str(original), requestSha256=request['requestSha256'],
            requestFileSha256=owner.W.sha(original), networkAttempts=[])
        owner.W.atomic(intent, origin)
    if not source.is_file():
        attempts = origin['networkAttempts']
        if len(attempts) >= 2: raise ValueError('Offensive recovery exhausted its two recorded network attempts')
        attempt = dict(attempt=len(attempts)+1, status='started', startedAtUtc=owner.W.TX.now())
        attempts.append(attempt); owner.W.atomic(intent, origin)
        try:
            url = f'https://statsapi.mlb.com/api/v1.1/game/{pk}/feed/live'
            with urllib.request.urlopen(urllib.request.Request(url, headers={'Accept':'application/json'}), timeout=60) as response:
                raw = response.read(64*1024*1024+1)
            # Preserve received bytes even when parsing/identity checks fail.
            immutable(owner, directory/('attempt-'+str(len(attempts))+'.json'), raw)
            if len(raw) > 64*1024*1024: raise ValueError('Offensive response exceeds single-game size bound')
            document = json.loads(raw)
            if str(document.get('gamePk')) != pk or owner.C.CONTEXT_KEY in document:
                raise ValueError('Recovered response is not the requested original game payload')
            immutable(owner, source, raw)
        except (OSError, ValueError, TypeError) as error:
            attempt.update(status='failed', error=str(error), finishedAtUtc=owner.W.TX.now())
            owner.W.atomic(intent, origin); raise
        attempt.update(status='retained', sha256=hashlib.sha256(raw).hexdigest(), finishedAtUtc=owner.W.TX.now())
        owner.W.atomic(intent, origin)
    value = dict(origin, path=str(source), sha256=owner.W.sha(source), acquiredAtUtc=owner.W.TX.now())
    owner.W.atomic(receipt, value)
    return witness(owner, state, receipt)


def retire(owner, state, result):
    """Retire only this owner's successful transient response after promotion."""
    source = result.get('sourceWitness') or {}
    if source.get('kind') != 'targeted-reacquisition' or result.get('status') not in {'complete','already-complete'}:
        return
    path = Path(source['path']); root = (state/'pipeline/quarantine/mlb-game'/result['gamePk']).resolve()
    if path.name != 'input.json' or not path.resolve().is_relative_to(root) or not path.parent.name.startswith(PREFIX):
        return  # A different recovery owner retains and retires its own bytes.
    receipt = path.with_name('acquisition.json')
    promotion = Path(result['promotionEvidence']); marker = owner.W.read(promotion)
    addition = marker.get('retainedSourceProjection') if result.get('mutation') == 'retained-source-proof-projection' else marker.get('targetedAddition')
    if not addition or addition.get('sourceWitness') != source:
        raise ValueError('Offensive retirement does not match its successful promotion')
    identity = dict(promotionEvidence=str(promotion),promotionSha256=owner.W.sha(promotion),
                    acquisitionSha256=owner.W.sha(receipt),sourceSha256=source['sha256'])
    retirement = path.with_name('retirement.json')
    if retirement.exists():
        if retired(owner,receipt) != identity: raise ValueError('Offensive retirement identity changed')
    else:
        if not path.is_file() or owner.W.sha(path) != source['sha256']:
            raise ValueError('Offensive response changed before retirement')
        owner.W.atomic(retirement,identity)  # A stop during cleanup cannot authorize another GET.
    for candidate in [path,*sorted(path.parent.glob('attempt-*.json'))]:
        if candidate.is_file() and owner.W.sha(candidate) == source['sha256']: candidate.unlink()
