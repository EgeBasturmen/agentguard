"""Finite server observations, never remote process attestation."""
import math

CONTACT_SECONDS=30


def observation(runner,jobs,*,verified,authorized,now):
    seen=runner['last_seen']
    valid=verified and isinstance(seen,(int,float)) and math.isfinite(seen) and 0<=now-seen<=CONTACT_SECONDS
    authorization='revoked' if runner['revoked'] else 'authorized' if authorized else 'issuer_authority_lost'
    connection=('recent_contact' if valid else 'disconnected' if verified else 'unverified')
    active=[j for j in jobs if j['state'] in {'leased','running'}]
    unresolved=[j for j in jobs if j['state']=='error' and (j['cleanup']=='unverified' or j['reserved_seconds'] or j['reserved_model_tokens'] or j['reserved_model_cost'])]
    execution='idle' if valid and authorization=='authorized' else 'not_observed'
    current=None;recovery=bool(unresolved)
    if active:
        execution='unknown_execution';recovery=True
        if len(active)==1:
            job=active[0];current=dict(id=job['id'],state=job['state'],cancellation_requested=bool(job['cancel']))
            numeric=all(isinstance(job.get(k),(int,float)) and math.isfinite(job[k]) for k in ('lease_until','started','updated','reserved_seconds'))
            live=numeric and job['lease'] and job['lease_until']>now and job['started']+job['reserved_seconds']>now and 0<=now-job['updated']<=CONTACT_SECONDS
            if valid and authorization=='authorized' and live:
                execution='active' if job['state']=='running' else 'admitted'
                recovery=bool(unresolved)
    if unresolved and not active:execution='unknown_execution'
    return dict(schema_version=1,observed_at=now,connection=connection,authorization=authorization,
        execution=execution,delivery='not_reported',local_process='not_reported',
        last_verified_contact=seen if verified else None,current_job=current,
        recovery_required=recovery,unresolved_jobs=len(unresolved),
        guidance='Inspect local cache; recovery requires explicit operator action.' if recovery else 'Recent contact does not prove a live process.',
        behavioral_evidence=False,authorizes_release=False,authentication_counters_may_change=True)
