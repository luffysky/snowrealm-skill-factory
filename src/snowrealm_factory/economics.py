"""Explicit hypothetical unit economics, integer minor units, no sales predictions."""
import re

FIELDS={'currency','price_minor','fee_bps','unit_cost_minor','setup_cost_minor','fixed_cost_minor','units'}


def evaluate(p):
    if not isinstance(p,dict) or set(p)!=FIELDS:
        raise ValueError('invalid scenario fields')
    if not isinstance(p['currency'],str) or not re.fullmatch(r'[A-Z]{3}',p['currency']):
        raise ValueError('currency code required')
    for k in FIELDS-{'currency'}:
        if type(p[k]) is not int or not 0<=p[k]<=10**12:
            raise ValueError('nonnegative integer required')
    if p['fee_bps']>10000: raise ValueError('fee exceeds 100 percent')
    fee=(p['price_minor']*p['fee_bps']+9999)//10000
    margin=p['price_minor']-fee-p['unit_cost_minor']
    fixed=p['setup_cost_minor']+p['fixed_cost_minor']
    return {'currency':p['currency'],'scenario':'HYPOTHETICAL','units':p['units'],
            'revenue_minor':p['price_minor']*p['units'],'fee_per_unit_minor':fee,
            'contribution_per_unit_minor':margin,'total_cost_minor':fixed+(fee+p['unit_cost_minor'])*p['units'],
            'net_minor':margin*p['units']-fixed,
            'break_even_units':0 if fixed==0 and margin>=0 else (fixed+margin-1)//margin if margin>0 else None,
            'production_authorized':False}
