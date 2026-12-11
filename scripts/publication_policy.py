"""Public edition eligibility guard. The JS offline builder uses the same policy file."""
import json
from pathlib import Path

POLICY = json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf-8'))
ALLOWED = frozenset(POLICY['listings'])
DISCOVERY = frozenset(POLICY['discoveryDiagnostics'])


def _eligible(item):
    if not isinstance(item, dict) or item.get('source') not in ALLOWED or item.get('publicationEligible') is False:
        return False
    for name in ('alternatives', 'corroboration'):
        nested = item.get(name, [])
        if not isinstance(nested, list) or not all(_eligible(child) for child in nested):
            return False
    return True


def check_public(data):
    if data.get('distribution') != 'public':
        raise ValueError('Build public Pages from a fresh --public refresh')
    if any(item.get('source') in DISCOVERY for item in data['listings']):
        raise ValueError('Discovery candidates must never enter public listings')
    if not all(_eligible(item) for item in data['listings']):
        raise ValueError('Private provider input present or missing listing provenance')
    if any(source['id'] not in ALLOWED | DISCOVERY and source['status'] != 'unsupported' for source in data['sources']):
        raise ValueError('Public build contains a restricted source')
