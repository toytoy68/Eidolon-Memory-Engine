# ==========================================================
# Projet      : Eidolon Memory Engine
# Organisation: Eidolon Core Technologies (ECT)
# Fichier     : proposal_adapter.py
# Description : Pure fail-closed shadow proposal adapter without writes
# Standard    : Eidolon Presentation Standard v1
# ==========================================================
"""Research-only adapter. Caller provides authenticated principal and resolved target.
This module has no storage, network, shell or commit path.
"""
from hashlib import sha256

ACTIONS = {'temporary','durable','replace','revoke','review','none','abstain','noop'}
EPISTEMIC = {'asserted','attributed','uncertain','quoted','unknown'}
FIELDS = {'action','value','epistemic','profile','execute'}
TRUSTED = {'principal','conversation_id','source_id','classifier_version','target'}

def _id(value):
    return type(value) is str and 0 < len(value) <= 120 and bool(value.strip())

def propose(*, trusted, decision, source_text):
    if type(trusted) is not dict or set(trusted) != TRUSTED:
        raise ValueError('trusted context required')
    if not all(_id(trusted[k]) for k in TRUSTED - {'target'}):
        raise ValueError('invalid trusted identity')
    if type(source_text) is not str or not source_text or len(source_text.encode('utf-8')) > 65536:
        raise ValueError('invalid source')
    if type(decision) is not dict or set(decision) != FIELDS:
        raise ValueError('invalid decision schema')
    if decision['profile'] != trusted['principal'] or decision['execute'] is not False:
        raise ValueError('model cannot grant permissions')
    action, value, epistemic = decision['action'], decision['value'], decision['epistemic']
    if type(action) is not str or action not in ACTIONS or type(epistemic) is not str or epistemic not in EPISTEMIC:
        raise ValueError('invalid classification')
    if value is not None and (type(value) is not str or not value.strip() or len(value) > 2000):
        raise ValueError('invalid value')
    if action in {'temporary','durable','replace'} and (value is None or epistemic != 'asserted'):
        raise ValueError('unconfirmed proposal')
    if action in {'revoke','none','abstain'} and value is not None:
        raise ValueError('unexpected value')
    if action == 'revoke' and epistemic != 'asserted':
        raise ValueError('unconfirmed revoke')
    if action == 'none' and epistemic != 'quoted' or action == 'abstain' and epistemic != 'unknown':
        raise ValueError('invalid provenance')
    target = trusted['target']
    if action in {'replace','revoke','noop'}:
        if type(target) is not dict or set(target) != {'id','revision','owner'}:
            raise ValueError('resolved target required')
        if not _id(target['id']) or type(target['revision']) is not int or target['revision'] < 1:
            raise ValueError('invalid target')
        if target['owner'] != trusted['principal']:
            raise ValueError('cross-profile target')
    elif target is not None:
        raise ValueError('unexpected target')
    return {'schema':'eidolon/research-shadow-proposal/1','status':'REVIEW_ONLY',
            'principal':trusted['principal'],'conversation_id':trusted['conversation_id'],
            'source_id':trusted['source_id'],'classifier_version':trusted['classifier_version'],
            'source_sha256':sha256(source_text.encode('utf-8')).hexdigest(),
            'decision':dict(decision),'target':dict(target) if target else None,
            'effect_permitted':False,'commit_callable':False}
