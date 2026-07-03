import os
import json
import re
import streamlit as st
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="AI Trip Planner", page_icon="🧳", layout="wide")

st.markdown(
    """
    <style>
    .hero-box {
        background: linear-gradient(90deg, #4F8BF9, #7b61ff);
        border-radius: 16px;
        padding: 20px 24px;
        color: white;
        margin-bottom: 18px;
    }
    .day-card {
        background: #f7f7fa;
        border-radius: 14px;
        padding: 16px 18px;
        margin-bottom: 14px;
        border-left: 5px solid #4F8BF9;
    }
    .day-title {
        font-size: 18px;
        font-weight: 700;
        margin-bottom: 8px;
        color: #243447;
    }
    .activity {
        font-size: 14px;
        margin: 4px 0;
        color: #334155;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="hero-box">
        <h2 style="margin:0;">🧳 Smart AI Trip Planner</h2>
        <p style="margin:5px 0 0 0;">Create polished, personalized itineraries with flexible preferences, better controls, and a more premium planner experience.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.write("Plan smarter with a travel experience that feels closer to the big travel apps you already use.")


def generate_with_fallback(api_key: str, prompt: str) -> str:
    genai.configure(api_key=api_key)
    model_names = ["gemini-flash-latest", "gemini-2.5-flash", "gemini-2.5-flash-lite"]
    last_error = None

    for model_name in model_names:
        try:
            model = genai.GenerativeModel(model_name)
            response = model.generate_content(prompt)
            return response.text.strip()
        except Exception as exc:
            last_error = exc

    raise RuntimeError(f"All Gemini model attempts failed. Last error: {last_error}")


def parse_interests(selected_interests, custom_interest_text):
    items = []
    for interest in selected_interests or []:
        cleaned = interest.strip()
        if cleaned and cleaned.lower() not in {item.lower() for item in items}:
            items.append(cleaned)

    if custom_interest_text:
        for chunk in custom_interest_text.split(","):
            cleaned = chunk.strip()
            if cleaned and cleaned.lower() not in {item.lower() for item in items}:
                items.append(cleaned)

    return items


def normalize_destination(value):
    return re.sub(r"[^a-z0-9]+", " ", value.lower()).strip()


DESTINATION_DB = {
    "hong kong": {
        "destination": "Hong Kong",
        "summary": "A compact city break with skyline views, great food, markets, and a mix of modern neighborhoods and classic waterfront districts.",
        "best_time_to_visit": "Visit in autumn or spring for comfortable weather and clear views.",
        "days": [
            {
                "day": 1,
                "title": "Victoria Harbour & Central",
                "activities": [
                    "Morning: Take the Star Ferry from Tsim Sha Tsui to Central and enjoy the waterfront skyline.",
                    "Afternoon: Ride the tram up to Victoria Peak for panoramic city views.",
                    "Evening: Eat dinner in Soho or Lan Kwai Fong and watch the lights across the harbour."
                ],
                "food_tip": "Start with dim sum in Central or a roast meat lunch in Sheung Wan.",
                "stay_tip": "Stay near Central or Tsim Sha Tsui to reduce travel time."
            },
            {
                "day": 2,
                "title": "Tsim Sha Tsui & Avenue of Stars",
                "activities": [
                    "Morning: Explore the waterfront promenade and the Avenue of Stars.",
                    "Afternoon: Visit the Hong Kong Cultural Centre area and browse nearby shopping streets.",
                    "Evening: Enjoy a harbour sunset cruise or dinner with skyline views."
                ],
                "food_tip": "Try egg waffles, seafood noodles, or a local cha chaan teng meal.",
                "stay_tip": "Leave room for a relaxed evening walk along the promenade."
            },
            {
                "day": 3,
                "title": "Ngong Ping & Big Buddha",
                "activities": [
                    "Morning: Take the cable car to Ngong Ping and visit the Tian Tan Buddha.",
                    "Afternoon: Walk through Po Lin Monastery and enjoy the mountain scenery.",
                    "Evening: Return to the city for a casual dinner and a slower evening."
                ],
                "food_tip": "Sample vegetarian dishes near the monastery area or a local noodle shop back in the city.",
                "stay_tip": "Start early so the mountain visit feels calm rather than rushed."
            },
            {
                "day": 4,
                "title": "Mong Kok & Temple Street",
                "activities": [
                    "Morning: Explore the streets around Mong Kok and the local shopping areas.",
                    "Afternoon: Visit Temple Street Night Market and browse the stalls and street food spots.",
                    "Evening: Enjoy a lively night in the Kowloon district."
                ],
                "food_tip": "Try local street snacks and a late-night dessert stop around Mong Kok.",
                "stay_tip": "Keep your bag secure in crowded market areas."
            },
            {
                "day": 5,
                "title": "Old Hong Kong & Local Neighbourhoods",
                "activities": [
                    "Morning: Visit a heritage or history spot such as the Hong Kong Museum of History.",
                    "Afternoon: Explore a local neighborhood such as Sham Shui Po for markets and everyday city life.",
                    "Evening: Finish with a rooftop drink or a final harbour-side dinner before departure."
                ],
                "food_tip": "Look for a neighborhood dai pai dong or a classic local café for your last meal.",
                "stay_tip": "Use the MTR for fast, low-stress transport between neighborhoods."
            }
        ],
        "budget_tip": "Use the MTR, choose one paid scenic activity each day, and mix it with free walks and markets.",
        "packing_tip": "Pack light layers, comfortable shoes, and a compact umbrella.",
        "transport_tip": "The MTR is the easiest way to move around quickly; the Star Ferry is great for scenic hops."
    }
}


def build_fallback_trip(destination, days, budget, trip_style, pace, travel_with, interests, custom_interests, must_visit, notes):
    destination_key = normalize_destination(destination)
    if destination_key in DESTINATION_DB:
        profile = DESTINATION_DB[destination_key]
        trip_days = []
        base_days = profile["days"]
        for index in range(days):
            base_day = base_days[index % len(base_days)].copy()
            day_num = index + 1
            title = base_day["title"]
            activities = list(base_day["activities"])
            if must_visit:
                activities[1] = f"Afternoon: Make time for your must-visit stop, {must_visit}, before continuing with the rest of the day."
            if pace == "Packed":
                activities[0] = activities[0].replace("Morning:", "Morning: Start early and")
            elif pace == "Slow":
                activities[0] = activities[0].replace("Morning:", "Morning: Ease into the day with a slower start and")

            trip_days.append(
                {
                    "day": day_num,
                    "title": title,
                    "activities": activities,
                    "food_tip": base_day["food_tip"],
                    "stay_tip": base_day["stay_tip"],
                }
            )

        return {
            "destination": profile["destination"],
            "summary": profile["summary"],
            "best_time_to_visit": profile["best_time_to_visit"],
            "days": trip_days,
            "budget_tip": profile["budget_tip"],
            "packing_tip": profile["packing_tip"],
            "transport_tip": profile["transport_tip"],
        }

    interest_pool = parse_interests(interests, custom_interests)
    if not interest_pool:
        interest_pool = ["local highlights"]

    pace_map = {
        "Slow": ["slow mornings", "a relaxed afternoon", "a calm evening"],
        "Balanced": ["a balanced start", "a flexible afternoon", "a memorable evening"],
        "Packed": ["an early start", "a full afternoon", "an energetic night"],
    }
    pace_phrases = pace_map.get(pace, pace_map["Balanced"])

    trip_days = []
    for day_num in range(1, days + 1):
        primary_interest = interest_pool[(day_num - 1) % len(interest_pool)]
        secondary_interest = interest_pool[day_num % len(interest_pool)] if len(interest_pool) > 1 else primary_interest
        opening = (
            f"Morning: Begin your day with a landmark, neighborhood walk, or breakfast stop in {destination}."
            if day_num == 1
            else f"Morning: Focus the morning around {primary_interest.lower()} and build the day around a real local stop."
        )
        midday = (
            f"Afternoon: Spend {pace_phrases[1]} on {secondary_interest.lower()}, mixing a notable attraction with some free time."
            if day_num < days
            else f"Afternoon: Keep the afternoon flexible with a mix of {secondary_interest.lower()} and a little downtime before your last evening."
        )
        evening = (
            f"Evening: End with a dinner at a well-known local spot and a final walk through an iconic district."
            if day_num < days
            else f"Evening: Close the trip with one memorable meal and a final stop in the most interesting part of {destination}."
        )

        if must_visit:
            midday = f"Afternoon: Make time for your must-visit stop, {must_visit}, before enjoying a flexible block around {secondary_interest.lower()}."

        if pace == "Packed":
            opening = f"Morning: Start early with a high-impact plan centered on {primary_interest.lower()} and nearby highlights."
            midday = f"Afternoon: Keep momentum going with a fuller schedule built around {secondary_interest.lower()} and a quick lunch stop."
        elif pace == "Slow":
            opening = f"Morning: Ease into the day with a slow breakfast, a scenic walk, and a gentle first look at {destination}."
            midday = f"Afternoon: Keep the middle of the day relaxed with {secondary_interest.lower()} and time for coffee, people-watching, or rest."

        plan = [opening, midday, evening]
        trip_days.append(
            {
                "day": day_num,
                "title": f"{primary_interest} focus",
                "activities": plan,
                "food_tip": f"Try a local specialty that fits your {primary_interest.lower()} interests and the vibe of the day.",
                "stay_tip": "Leave room for spontaneous cafes, scenic stops, or a relaxed break when the day feels too packed.",
            }
        )

    return {
        "destination": destination,
        "summary": f"This {days}-day plan balances iconic highlights with flexibility so your trip feels designed around your style rather than a generic template.",
        "best_time_to_visit": "Pick the season that matches your weather preferences, crowd tolerance, and the kind of activities you want most.",
        "days": trip_days,
        "budget_tip": f"For a {budget.lower()} trip, mix one paid highlight with free discovery to keep the experience rich without overspending.",
        "packing_tip": "Pack layers, comfortable shoes, a power bank, and a compact day bag.",
        "transport_tip": "Use public transit or rideshares where possible, and pre-book airport transfers if your arrival is late or your route is complex.",
    }


def normalize_trip(raw_trip, destination, days, budget, trip_style, pace, travel_with, interests, custom_interests, must_visit, notes):
    if isinstance(raw_trip, dict):
        trip = raw_trip
    else:
        trip = {}

    trip.setdefault("destination", destination)
    trip.setdefault("summary", f"A {days}-day {trip_style.lower()} getaway designed around {destination}.")
    trip.setdefault("best_time_to_visit", "Choose the season with the best weather and manageable crowds.")
    trip.setdefault("budget_tip", f"For a {budget.lower()} trip, mix one splurge experience with free sightseeing.")
    trip.setdefault("packing_tip", "Pack comfy shoes, a light layer, and a reusable water bottle.")
    trip.setdefault("transport_tip", "Use local transit where possible and keep a backup transfer option ready.")

    days_list = trip.get("days") or []
    if not isinstance(days_list, list):
        days_list = []

    normalized_days = []
    for index, day in enumerate(days_list[:days], start=1):
        if not isinstance(day, dict):
            continue
        activities = day.get("activities") or []
        if not isinstance(activities, list):
            activities = []
        activities = [a for a in activities if isinstance(a, str) and a.strip()]
        if not activities:
            activities = [f"Explore the highlights of {destination} at a relaxed pace."]
        normalized_days.append(
            {
                "day": day.get("day", index),
                "title": day.get("title", f"Day {index}"),
                "activities": activities,
                "food_tip": day.get("food_tip", "Try one memorable local specialty dish."),
                "stay_tip": day.get("stay_tip", "Leave room for spontaneous discoveries and local cafés."),
            }
        )

    while len(normalized_days) < days:
        normalized_days.append(
            {
                "day": len(normalized_days) + 1,
                "title": f"Day {len(normalized_days) + 1}",
                "activities": [
                    f"Morning: Discover a classic stop in {destination}.",
                    f"Afternoon: Enjoy a flexible block for {', '.join(interests) if interests else 'local highlights'}.",
                    f"Evening: Wrap up with a great dinner and a calm final stroll.",
                ],
                "food_tip": "Choose a local favorite from a well-reviewed spot.",
                "stay_tip": "Keep room in your schedule for spontaneous moments.",
            }
        )

    trip["days"] = normalized_days
    return trip


def build_prompt(destination, days, budget, trip_style, pace, travel_with, interests, custom_interests, must_visit, notes):
    interest_pool = parse_interests(interests, custom_interests)
    interests_str = ", ".join(interest_pool) if interest_pool else "general sightseeing"
    return f"""
You are an expert travel planner and local concierge. Create a polished, realistic {days}-day itinerary for a trip to {destination}.
Trip style: {trip_style}
Pace: {pace}
Budget: {budget}
Traveling with: {travel_with}
Interests: {interests_str}
Must-visit spots: {must_visit if must_visit else 'None'}
Extra notes: {notes if notes else 'None'}

Requirements:
- Use real, specific places, landmarks, neighborhoods, markets, museums, viewpoints, restaurants, or districts that actually exist for {destination}.
- Do not use generic filler. Avoid vague lines like 'explore the city' or 'visit local attractions' without naming real places.
- Make the plan feel practical and realistic for a traveler visiting that place in real life.
- Balance famous highlights with downtime and sensible travel flow.
- Include a real food recommendation each day and a useful stay tip.
- If {destination} is a country or broad region, choose a realistic city or region focus and make that explicit in the summary.
- Return ONLY valid JSON with this exact structure:
{{
  "destination": "string",
  "summary": "2-3 sentence overview of the trip",
  "best_time_to_visit": "string",
  "days": [
    {{
      "day": 1,
      "title": "short catchy title for the day",
      "activities": [
        "Morning: ...",
        "Afternoon: ...",
        "Evening: ..."
      ],
      "food_tip": "one local food recommendation for the day",
      "stay_tip": "one useful tip for the day"
    }}
  ],
  "budget_tip": "one money-saving or budget-relevant tip",
  "packing_tip": "one useful packing tip for this destination",
  "transport_tip": "one practical transport tip"
}}
"""


def render_trip(trip):
    st.success(f"Here’s your {len(trip.get('days', []))}-day plan for {trip.get('destination', 'your destination')}.")
    st.write(trip.get("summary", ""))

    if trip.get("best_time_to_visit"):
        st.caption(f"🗓️ Best time to visit: {trip.get('best_time_to_visit')}")

    for day in trip.get("days", []):
        title = day.get("title", f"Day {day.get('day', 1)}")
        with st.expander(f"Day {day.get('day', 1)}: {title}", expanded=False):
            for activity in day.get("activities", []):
                st.write(f"• {activity}")
            st.write(f"🍽️ Food tip: {day.get('food_tip', '')}")
            st.write(f"🏨 Stay tip: {day.get('stay_tip', '')}")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.info(f"💰 **Budget tip:** {trip.get('budget_tip', '')}")
    with col2:
        st.info(f"🎒 **Packing tip:** {trip.get('packing_tip', '')}")
    with col3:
        st.info(f"🚇 **Transport tip:** {trip.get('transport_tip', '')}")

    plain_text = f"AI Trip Planner - {trip.get('destination', 'Your destination')}\n\n{trip.get('summary', '')}\n\n"
    for day in trip.get("days", []):
        plain_text += f"Day {day.get('day')}: {day.get('title')}\n"
        for activity in day.get("activities", []):
            plain_text += f"  - {activity}\n"
        plain_text += f"  Food tip: {day.get('food_tip', '')}\n"
        plain_text += f"  Stay tip: {day.get('stay_tip', '')}\n\n"
    plain_text += f"Budget tip: {trip.get('budget_tip', '')}\nPacking tip: {trip.get('packing_tip', '')}\nTransport tip: {trip.get('transport_tip', '')}\n"

    st.download_button(
        "⬇️ Download itinerary (.txt)",
        data=plain_text,
        file_name=f"{trip.get('destination', 'trip').replace(' ', '_')}_itinerary.txt",
        mime="text/plain",
    )


with st.sidebar:
    st.header("🔑 Setup")
    api_key_input = st.text_input(
        "Gemini API Key",
        type="password",
        value=os.getenv("GEMINI_API_KEY", ""),
        help="Get a free key at https://aistudio.google.com/apikey",
    )
    st.caption("Your key stays local and is only used for this session.")
    if st.button("✨ Fill sample trip"):
        st.session_state.destination = "Santorini, Greece"
        st.session_state.days = 4
        st.session_state.budget = "Moderate"
        st.session_state.trip_style = "Relaxing"
        st.session_state.pace = "Balanced"
        st.session_state.travel_with = "Couple"
        st.session_state.interests = ["Food", "Nature", "Relaxation"]
        st.session_state.custom_interests = "photography, wineries"
        st.session_state.must_visit = "Sunset viewpoints"
        st.session_state.notes = "I love good food, slow mornings, and scenic views."
    st.markdown("---")
    st.caption("Built with Streamlit + Gemini")

with st.form("trip_form"):
    col1, col2 = st.columns(2)
    with col1:
        destination = st.text_input("Destination", key="destination", placeholder="e.g. Goa, India")
        days = st.number_input("Number of days", key="days", min_value=1, max_value=14, value=3)
        budget = st.selectbox("Budget", ["Budget-friendly", "Moderate", "Luxury"], key="budget")
    with col2:
        trip_style = st.selectbox(
            "Trip vibe",
            ["Relaxing", "Adventure", "Foodie", "Culture", "Family-friendly", "Romantic"],
            key="trip_style",
        )
        pace = st.selectbox("Travel pace", ["Slow", "Balanced", "Packed"], key="pace")
        travel_with = st.selectbox("Traveling with", ["Solo", "Couple", "Family", "Friends"], key="travel_with")

    interests = st.multiselect(
        "Interests",
        ["Food", "Adventure", "Culture & History", "Nature", "Nightlife", "Relaxation", "Shopping"],
        default=["Food", "Culture & History"],
        key="interests",
    )
    custom_interests = st.text_input(
        "Custom interests (optional)",
        key="custom_interests",
        placeholder="e.g. photography, spa, wine tasting",
    )
    must_visit = st.text_input("Must-visit spots (optional)", key="must_visit", placeholder="e.g. beach clubs, markets, museums")
    notes = st.text_area(
        "Anything else?",
        key="notes",
        placeholder="e.g. avoid early mornings, prefer cafés, traveling with kids...",
    )
    submitted = st.form_submit_button("✨ Generate itinerary")

if submitted:
    if not api_key_input:
        st.error("Please enter your Gemini API key in the sidebar first.")
    elif not destination.strip():
        st.error("Please enter a destination.")
    else:
        try:
            with st.spinner("Planning your polished trip... ✈️"):
                prompt = build_prompt(destination, days, budget, trip_style, pace, travel_with, interests, custom_interests, must_visit, notes)
                raw_text = generate_with_fallback(api_key_input, prompt)

                if raw_text.startswith("```"):
                    raw_text = re.sub(r"^```(?:json)?\s*", "", raw_text, flags=re.IGNORECASE)
                    raw_text = re.sub(r"\s*```$", "", raw_text)

                parsed_trip = json.loads(raw_text)
                trip = normalize_trip(
                    parsed_trip,
                    destination,
                    days,
                    budget,
                    trip_style,
                    pace,
                    travel_with,
                    interests,
                    custom_interests,
                    must_visit,
                    notes,
                )

            st.session_state["last_trip"] = trip
            render_trip(trip)
        except json.JSONDecodeError:
            st.warning("The AI response was not valid JSON, so I switched to a reliable fallback plan for you.")
            trip = build_fallback_trip(destination, days, budget, trip_style, pace, travel_with, interests, custom_interests, must_visit, notes)
            st.session_state["last_trip"] = trip
            render_trip(trip)
        except Exception as e:
            st.warning(f"The AI service had an issue, so I generated a strong fallback itinerary instead: {e}")
            trip = build_fallback_trip(destination, days, budget, trip_style, pace, travel_with, interests, custom_interests, must_visit, notes)
            st.session_state["last_trip"] = trip
            render_trip(trip)

if "last_trip" in st.session_state and not submitted:
    st.markdown("---")
    st.subheader("🧭 Latest itinerary")
    render_trip(st.session_state["last_trip"])
