# 🧳 AI Trip Planner

A Streamlit app that generates a personalized day-by-day travel itinerary using Google's Gemini AI — just enter a destination, number of days, budget, and interests.

## Features
- Day-by-day itinerary with morning/afternoon/evening activities
- Local food recommendations per day
- Budget and packing tips
- Downloadable itinerary as a `.txt` file
- Clean, card-based UI

## Setup (VS Code)

1. **Open this folder in VS Code**
   `File → Open Folder → ai_trip_planner`

2. **(Optional but recommended) Create a virtual environment**
   ```bash
   python -m venv venv
   venv\Scripts\activate      # Windows
   source venv/bin/activate   # macOS/Linux
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Get a free Gemini API key**
   Go to https://aistudio.google.com/apikey and generate a key (no credit card required).

5. **Add your API key** — two options:
   - Paste it directly into the sidebar when the app runs, OR
   - Copy `.env.example` to `.env` and paste your key there:
     ```
     GEMINI_API_KEY=your_actual_key_here
     ```

6. **Run the app**
   ```bash
   streamlit run app.py
   ```

7. Your browser will open at `http://localhost:8501` — enter a destination and click **Generate Itinerary**.




