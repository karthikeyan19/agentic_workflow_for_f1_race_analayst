def input_router(state: dict) -> dict:
    if not state.get('question', '').strip():
        return {'error': 'A race strategy question is required.'}
    if int(state.get('season', 0)) < 2018:
        return {'error': 'Detailed timing analysis in this MVP is supported for 2018 onwards.'}
    return {}
