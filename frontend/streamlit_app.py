import os
import requests
import streamlit as st

st.set_page_config(page_title='F1 Race Strategy Analyst', page_icon='🏎️', layout='wide')
st.title('🏎️ F1 Race Strategy Analyst')
st.caption('Historical F1 analysis with specialist agents, bounded critique and targeted re-analysis.')
with st.form('race_analysis'):
    c1, c2 = st.columns(2)
    season = c1.number_input('Season', min_value=2018, max_value=2035, value=2024)
    grand_prix = c2.text_input('Grand Prix', value='Monaco')
    question = st.text_area('Strategy question', value='How did tyre degradation and pit-stop timing affect the race?')
    drivers = st.text_input('Drivers (optional, comma-separated)', placeholder='LEC, VER')
    retries = st.slider('Maximum retry rounds', 0, 3, 2)
    submitted = st.form_submit_button('Analyse race', type='primary')
if submitted:
    payload = {'season': int(season), 'grand_prix': grand_prix, 'question': question, 'drivers': [x.strip().upper() for x in drivers.split(',') if x.strip()], 'max_retries': retries}
    try:
        with st.spinner('Loading session, analysing and reviewing evidence...'):
            response = requests.post(os.getenv('API_BASE_URL', 'http://localhost:8000') + '/analyze', json=payload, timeout=300)
            response.raise_for_status()
        result = response.json()
        st.subheader(result.get('title', 'Analysis'))
        st.write(result.get('answer', ''))
        validation = result.get('validation', {})
        if validation.get('passed'):
            st.success(f"Validation passed after {validation.get('retry_rounds', 0)} retry round(s).")
        else:
            st.warning('Unresolved validation limitations remain. See details below.')
        with st.expander('Evidence', expanded=True): st.json(result.get('evidence', {}))
        with st.expander('Critic findings'): st.json(result.get('critique', {}))
        with st.expander('Final validation'): st.json(validation)
        st.info(result.get('disclaimer', ''))
    except requests.RequestException as exc:
        st.error(f'API request failed: {exc}')
