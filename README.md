# RailGuard AI

AI-Powered Railway Traffic Management System, built as a hackathon prototype in Streamlit.

> All train data is simulated. Delay and risk scores come from transparent rules, not a trained model. Broadcasts are only logged; nothing is sent.

## The problem
Controllers need to see delays and section conflicts early, before trains queue up.

## Features (50)
- **Dashboard:** network map, headline metrics, workflow, network health, 24-hour delay forecast
- **Simulation:** zone filter, weather, hour of day, CSV upload
- **Trains:** live map, search, filters, details, delay prediction, explained risk score, CSV export
- **AI control:** conflict detection, priority advice, what-if delay, speed, platform and signal advisories
- **Alerts:** severity, acknowledgement, English and Hindi messages, activity log
- **Infrastructure:** track health, maintenance priority, weather risk, level crossings
- **Reports:** field reports and summary download

## How it works
1. Collect train and track data
2. Apply weather and peak-hour load
3. Score delay and risk
4. Detect section conflicts
5. Advise the controller

## Tech stack
Python, Streamlit, pandas, NumPy, Plotly

## Run locally
```bash
pip install -r requirements.txt
streamlit run railguard_app.py
```

## Future scope
- Train a delay-prediction model on historical data
- Connect live railway and weather feeds
- Add controller logins and real SMS alerts
