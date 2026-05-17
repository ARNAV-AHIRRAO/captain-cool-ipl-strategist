import os
from dotenv import load_dotenv
from google import genai
from data.match_context import MatchContext, TeamLineup, VenueInfo
from orchestrator.debate_loop import run_debate
from orchestrator.synthesiser import synthesise

load_dotenv()

def main():
    api_key = os.environ.get("GEMINI_API_KEY", "MOCK_KEY")
    client = genai.Client(api_key=api_key)

    if api_key in ("MOCK_KEY", "YOUR_GEMINI_API_KEY"):
        class MockResponse:
            def __init__(self, text):
                self.text = text
        def mock_generate_content(*args, **kwargs):
            return MockResponse("Mock response generated.")
        client.models.generate_content = mock_generate_content
    match = MatchContext(
        match_id="IPL2026_PBKS_RCB",
        team_home=TeamLineup(
            name="Punjab Kings",
            players=["Shikhar Dhawan", "Jonny Bairstow", "Prabhsimran Singh", "Liam Livingstone", "Sam Curran", "Jitesh Sharma", "Shashank Singh", "Harshal Patel", "Kagiso Rabada", "Rahul Chahar", "Arshdeep Singh"],
            captain="Sam Curran",
            wicketkeeper="Jitesh Sharma"
        ),
        team_away=TeamLineup(
            name="Royal Challengers Bengaluru",
            players=["Virat Kohli", "Faf du Plessis", "Will Jacks", "Rajat Patidar", "Glenn Maxwell", "Dinesh Karthik", "Mahipal Lomror", "Mohammed Siraj", "Lockie Ferguson", "Yash Dayal", "Swapnil Singh"],
            captain="Faf du Plessis",
            wicketkeeper="Dinesh Karthik"
        ),
        venue=VenueInfo(
            stadium="HPCA Stadium",
            city="Dharamshala",
            pitch_type="batting-friendly",
            avg_first_innings_score=200,
            dew_factor=False
        ),
        toss_winner="Punjab Kings",
        toss_decision="field",
        weather="clear",
        additional_notes="PBKS batting (10/1 after 1.3 overs). Chasing RCB's massive 222-run total. Required run rate over 11 against a roaring RCB bowling attack."
    )

    rounds = int(os.getenv("DEBATE_ROUNDS", "3"))
    print(f"\n🏏 Starting {rounds}-round strategy debate...\n")
    transcript = run_debate(client=client, match_context=match, rounds=rounds, verbose=True)
    final_strategy = synthesise(client=client, debate_transcript=transcript, team_home_name=match.team_home.name, team_away_name=match.team_away.name)

    os.makedirs("outputs", exist_ok=True)
    output_path = f"outputs/{match.match_id}_strategy.md"
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(final_strategy)
    print(f"\n✅ Strategy saved to {output_path}")

if __name__ == "__main__":
    main()
