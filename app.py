import os
import time
import streamlit as st
from dotenv import load_dotenv
from google import genai
from data.match_context import MatchContext, TeamLineup, VenueInfo
from agents.stats_analyst import StatsAnalystAgent
from agents.strategist import StrategistAgent
from agents.devils_advocate import DevilsAdvocateAgent
from orchestrator.synthesiser import synthesise

load_dotenv()

st.set_page_config(page_title="IPL Strategist AI", page_icon="🏏", layout="wide")

st.title("🏏 Multi-Agent IPL Match Strategist")
st.markdown("A Gemini-powered agentic system that debates and recommends actionable match strategies.")

# Sidebar Inputs
st.sidebar.header("Match Context Inputs")
team_batting = st.sidebar.text_input("Team Batting", "Mumbai Indians")
team_bowling = st.sidebar.text_input("Team Bowling", "Chennai Super Kings")

st.sidebar.subheader("Match State")
innings = st.sidebar.selectbox("Innings", [1, 2])
current_score = st.sidebar.text_input("Current Score", "0/0")
overs = st.sidebar.text_input("Overs Completed", "0.0")

st.sidebar.subheader("Venue & Pitch")
venue = st.sidebar.text_input("Venue", "Wankhede Stadium")
city = st.sidebar.text_input("City", "Mumbai")
pitch_type = st.sidebar.selectbox("Pitch Conditions", ["batting-friendly", "turning", "two-paced", "flat"])
dew_factor = st.sidebar.checkbox("Dew Expected?", True)

st.sidebar.subheader("Additional Notes")
notes = st.sidebar.text_area("Notes", "Pathirana returning from injury. Required Run Rate: N/A")

if st.sidebar.button("Generate Strategy"):
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key or api_key == "YOUR_GEMINI_API_KEY":
        st.error("Please add your actual Gemini API key to the .env file!")
        st.stop()
        
    client = genai.Client(api_key=api_key)
    
    match = MatchContext(
        match_id="LIVE_MATCH",
        team_home=TeamLineup(name=team_batting, players=[], captain="TBD", wicketkeeper="TBD"),
        team_away=TeamLineup(name=team_bowling, players=[], captain="TBD", wicketkeeper="TBD"),
        venue=VenueInfo(stadium=venue, city=city, pitch_type=pitch_type, avg_first_innings_score=170, dew_factor=dew_factor),
        toss_winner=team_batting, toss_decision="bat" if innings == 1 else "bowl",
        phase=f"Innings {innings}, {overs} overs bowled",
        additional_notes=f"Current Score: {current_score}. {notes}"
    )

    rounds = int(os.environ.get("DEBATE_ROUNDS", "1"))

    analyst = StatsAnalystAgent(client)
    strat = StrategistAgent(client)
    devil = DevilsAdvocateAgent(client)
    
    history = []
    seed_prompt = f"We are preparing the match strategy for {team_batting} vs {team_bowling} at {venue}, {city}. Current state: {current_score} in {overs} overs. Stats Analyst, please open with your full data brief and fetch live weather for the city using your tools."

    st.markdown("### 🗣️ Multi-Agent Debate Loop")
    
    chat_container = st.container()
    
    def _to_gemini_history(hist):
        return [{"role": h["role"], "content": h["content"]} for h in hist]

    for round_num in range(1, rounds + 1):
        with chat_container:
            st.divider()
            st.markdown(f"**Round {round_num} / {rounds}**")
            
            # Stats Analyst
            analyst_prompt = seed_prompt if round_num == 1 else f"Round {round_num}: The Devil's Advocate raised concerns:\n{history[-1]['content']}\n\nProvide additional data or fetch weather."
            with st.chat_message("user", avatar="📊"):
                st.markdown("**Stats Analyst is thinking...**")
                time.sleep(16) # Rate limit buffer for Free Tier
                try:
                    response = analyst.analyse(match, _to_gemini_history(history), analyst_prompt)
                    st.markdown(response)
                    history.append({"agent": "analyst", "role": "user", "content": response})
                except Exception as e:
                    st.error(f"Error: {e}")
                    st.stop()

            # Strategist
            strat_prompt = f"Round {round_num}: Based on the stats brief above, {'propose your initial strategic plan.' if round_num == 1 else 'refine your plan.'}"
            with st.chat_message("assistant", avatar="🎯"):
                st.markdown("**Strategist is formulating a plan...**")
                time.sleep(16)
                try:
                    response = strat.plan(match, _to_gemini_history(history), strat_prompt)
                    st.markdown(response)
                    history.append({"agent": "strategist", "role": "model", "content": response})
                except Exception as e:
                    st.error(f"Error: {e}")
                    st.stop()

            # Devil's Advocate
            devil_prompt = f"Round {round_num}: The Strategist has proposed a plan. Identify the most critical risks and assumptions."
            with st.chat_message("user", avatar="⚠️"):
                st.markdown("**Devil's Advocate is stress-testing...**")
                time.sleep(16)
                try:
                    response = devil.challenge(match, _to_gemini_history(history), devil_prompt)
                    st.markdown(response)
                    history.append({"agent": "devil", "role": "user", "content": response})
                except Exception as e:
                    st.error(f"Error: {e}")
                    st.stop()

    st.markdown("### 🏆 Final Synthesised Strategy")
    with st.spinner("Head Coach is synthesising the debate..."):
        time.sleep(16)
        try:
            final_strategy = synthesise(client, history, team_batting, team_bowling)
            st.success("Strategy Ready!")
            st.markdown(final_strategy)
        except Exception as e:
            st.error(f"Error: {e}")
