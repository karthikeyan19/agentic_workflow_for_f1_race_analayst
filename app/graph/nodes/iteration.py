import json
import os
import re

SECTIONS = {'pace', 'tyres', 'pits', 'events'}


def evidence_synthesis(state: dict) -> dict:
    return {'evidence': {'race': {'season': state['season'], 'grand_prix': state['grand_prix']}, 'question': state['question'], 'data_quality': state.get('data_quality', {}), 'circuit_history': state.get('circuit_history', {}), 'pace': state.get('pace', {}), 'tyres': state.get('tyres', {}), 'pits': state.get('pits', {}), 'events': state.get('events', {})}}


def deterministic_critic(state: dict) -> dict:
    evidence = state.get('evidence', {})
    findings = []
    for key in SECTIONS:
        section = evidence.get(key, {})
        if not section.get('available', False):
            findings.append({'section': key, 'severity': 'warning', 'reason': section.get('reason', 'Evidence unavailable for this section.'), 'retryable': False})
        elif not (section.get('method') or section.get('caveat')):
            findings.append({'section': key, 'severity': 'warning', 'reason': 'Analysis is missing a method or caveat.', 'retryable': True})
    if not evidence.get('data_quality', {}).get('valid'):
        findings.append({'section': 'data', 'severity': 'blocking', 'reason': 'Session data failed required checks.', 'retryable': False})
    return {'critique': {'passed': not any(f['severity'] == 'blocking' for f in findings), 'findings': findings, 'retry_targets': sorted({f['section'] for f in findings if f['retryable'] and f['section'] in SECTIONS}), 'critic_source': 'deterministic'}}


def llm_critic(state: dict) -> dict:
    if not os.getenv('OPENAI_API_KEY'):
        return {'critique': state.get('critique', {})}
    try:
        from langchain_openai import ChatOpenAI
        model = ChatOpenAI(model=os.getenv('OPENAI_MODEL', 'gpt-4o-mini'), temperature=0)
        prompt = ('Audit this F1 strategy evidence. Reject unsupported compound rankings across unrelated drivers or stints. Reject claims that pit timing caused an outcome unless the evidence connects the pit lap to race events. Return JSON with unsupported_claims, contradictions, missing_context, retry_targets (only pace, tyres, pits, events), verdict (pass/revise). Never invent facts.\n' + json.dumps(state.get('evidence', {}), default=str))
        raw = model.invoke(prompt).content
        match = re.search(r'\{.*\}', str(raw), re.S)
        parsed = json.loads(match.group(0)) if match else {}
        current = state.get('critique', {})
        targets = [x for x in parsed.get('retry_targets', []) if x in SECTIONS]
        return {'critique': {**current, 'semantic_review': parsed, 'retry_targets': sorted(set(current.get('retry_targets', [])) | set(targets)), 'passed': current.get('passed', True) and parsed.get('verdict') != 'revise', 'critic_source': 'deterministic+llm'}}
    except Exception as exc:
        return {'critique': {**state.get('critique', {}), 'semantic_review_error': type(exc).__name__, 'critic_source': 'deterministic (LLM critic unavailable)'}}


def retry_router(state: dict) -> str:
    targets = state.get('critique', {}).get('retry_targets', [])
    return 'retry' if targets and int(state.get('retry_count', 0)) < int(state.get('max_retries', 2)) else 'validate'


def targeted_reanalysis(state: dict) -> dict:
    from app.graph.nodes.analysts import pace_node, tyre_node, pit_node, event_node
    runners = {'pace': pace_node, 'tyres': tyre_node, 'pits': pit_node, 'events': event_node}
    updates = {}
    for target in state.get('critique', {}).get('retry_targets', []):
        if target in runners:
            updates.update(runners[target](state))
    return {**updates, 'retry_count': int(state.get('retry_count', 0)) + 1}


def final_validator(state: dict) -> dict:
    issues = []
    if not state.get('data_quality', {}).get('valid'):
        issues.append('Required session data did not pass validation.')

    tyres = state.get('evidence', {}).get('tyres', {})
    stints = tyres.get('stints', []) if tyres.get('available') else []
    if stints:
        weak_fits = [s for s in stints if s.get('fit_rmse_seconds', 0) > 2.0]
        if len(weak_fits) == len(stints):
            issues.append('Tyre-age fits are too weak across all available stints for degradation conclusions.')

    pits = state.get('evidence', {}).get('pits', {})
    for stop in pits.get('stops', []):
        context = stop.get('event_context', {})
        if not context.get('track_status') and not context.get('race_control'):
            issues.append('A pit stop could not be matched to available lap or race-event context.')
            break

    if state.get('critique', {}).get('retry_targets') and int(state.get('retry_count', 0)) >= int(state.get('max_retries', 2)):
        issues.append('Retry budget reached with unresolved critique targets.')
    return {'validation': {'passed': not issues, 'blockers': issues, 'retry_rounds': int(state.get('retry_count', 0)), 'max_retry_rounds': int(state.get('max_retries', 2)), 'note': 'Unavailable inputs are disclosed, not fabricated.'}}


def report_generator(state: dict) -> dict:
    evidence, critique, validation = state.get('evidence', {}), state.get('critique', {}), state.get('validation', {})
    answer = 'Structured analysis generated. Inspect evidence, critic and final validation below.'
    if os.getenv('OPENAI_API_KEY'):
        try:
            from langchain_openai import ChatOpenAI
            model = ChatOpenAI(model=os.getenv('OPENAI_MODEL', 'gpt-4o-mini'), temperature=0)
            prompt = ('Answer the F1 strategy question only from supplied evidence. Distinguish observations, calculations and hypotheses. Do not rank compounds across unrelated drivers or stints. Do not claim a pit stop caused an outcome unless event timing is explicitly linked and causation remains uncertain. Do not invent team intent, radio, fuel, telemetry or tyre temperatures. State unavailable sections and unresolved blockers.\nQUESTION: ' + state['question'] + '\nEVIDENCE: ' + json.dumps(evidence, default=str) + '\nCRITIQUE: ' + json.dumps(critique, default=str) + '\nVALIDATION: ' + json.dumps(validation, default=str))
            answer = model.invoke(prompt).content
        except Exception as exc:
            answer += f' LLM synthesis unavailable ({type(exc).__name__}).'
    return {'report': {'title': f"{state['season']} {state['grand_prix']} — Race Strategy Analysis", 'answer': answer, 'evidence': evidence, 'critique': critique, 'validation': validation, 'disclaimer': 'Independent historical analysis, not official team data. Pace and tyre estimates are confounded by race conditions.'}}
