"""RailGuard AI - railway traffic management demo (all data is simulated).
Run:  pip install streamlit pandas numpy "plotly>=5.24"
      streamlit run railguard_app.py
"""
from datetime import datetime
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config("RailGuard AI", "🚆", layout="wide")
st.markdown("""<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap');
.stApp{background:#f6f9fc;color:#0d1630;font-family:Inter,sans-serif}
h1,h2,h3{color:#0d1630;font-weight:800}
[data-testid="stSidebar"]{background:#fff;border-right:1px solid #e3eaf2}
[data-testid="stMetric"]{background:#fff;border:1px solid #e3eaf2;border-top:4px solid #0891b2;border-radius:12px;padding:14px}
.hero{font-size:clamp(2.2rem,5vw,3.8rem);font-weight:800;line-height:1.1}
.hero span{background:linear-gradient(90deg,#0ea5e9,#10b981);-webkit-background-clip:text;color:transparent}
.card{background:#fff;border:1px solid #e3eaf2;border-radius:12px;padding:14px;margin-bottom:10px;min-height:110px}
.alert{background:#fff1f2;border-left:5px solid #dc2626;border-radius:8px;padding:12px;margin-bottom:8px}
</style>""", unsafe_allow_html=True)

STATIONS = {"Delhi": (28.64, 77.22), "Jaipur": (26.92, 75.79), "Ahmedabad": (23.02, 72.60),
            "Mumbai": (18.97, 72.82), "Pune": (18.53, 73.87), "Bengaluru": (12.98, 77.57),
            "Chennai": (13.08, 80.27), "Hyderabad": (17.39, 78.50), "Nagpur": (21.15, 79.09),
            "Bhopal": (23.27, 77.41), "Lucknow": (26.83, 80.92), "Patna": (25.60, 85.14),
            "Kolkata": (22.58, 88.34), "Guwahati": (26.18, 91.75)}
ROUTES = [("Delhi","Jaipur"),("Jaipur","Ahmedabad"),("Ahmedabad","Mumbai"),("Mumbai","Pune"),
          ("Pune","Bengaluru"),("Bengaluru","Chennai"),("Chennai","Hyderabad"),("Hyderabad","Nagpur"),
          ("Nagpur","Bhopal"),("Bhopal","Delhi"),("Delhi","Lucknow"),("Lucknow","Patna"),
          ("Patna","Kolkata"),("Kolkata","Guwahati")]
ZONE = dict(zip(STATIONS, ["North","North","West","West","West","South","South","South",
                           "Central","Central","North","East","East","East"]))
PRIORITY = {"Vande Bharat": 1, "Rajdhani": 2, "Express": 3, "Passenger": 4, "Freight": 5}
WEATHER = {"Clear": 0, "Rain": 10, "Heavy monsoon": 22, "Dense fog": 30}
COLORS = {"Low": "#16a34a", "Medium": "#f59e0b", "High": "#dc2626"}
ss = st.session_state
for key, default in {"seed": 7, "ack": set(), "log": [], "reports": []}.items():
    ss.setdefault(key, default)

def record(msg):
    ss.log.insert(0, f"{datetime.now():%H:%M:%S}  {msg}")

@st.cache_data
def make_trains(seed, n=60):
    r = np.random.default_rng(seed)
    rows = []
    for i in range(n):
        a, b = ROUTES[r.integers(len(ROUTES))]
        kind = str(r.choice(list(PRIORITY), p=[.1, .1, .35, .25, .2]))
        rows.append(dict(train=f"{12000+i*37}", type=kind, origin=a, destination=b,
                         progress=r.random(), speed=int(r.integers(35, 130)),
                         delay=int(r.gamma(1.4, 9)), track_wear=int(r.integers(5, 90))))
    return pd.DataFrame(rows)

# ---------- Sidebar ----------
st.sidebar.title("🚆 RailGuard AI")
page = st.sidebar.radio("Navigate", ["Home", "Command center", "Live map", "Trains",
                        "AI control", "Alerts", "Infrastructure", "Reports"])
zones = st.sidebar.multiselect("Zones", sorted(set(ZONE.values())), sorted(set(ZONE.values())))
weather = st.sidebar.selectbox("Simulate weather", list(WEATHER))
hour = st.sidebar.slider("Hour of day", 0, 23, 9)
if st.sidebar.button("New simulation"):
    ss.seed += 1
    ss.ack = set()
    record("Simulation refreshed")
upload = st.sidebar.file_uploader("Upload train CSV", type="csv")

df = make_trains(ss.seed)
if upload:
    try:
        new = pd.read_csv(upload, dtype={"train": str})
        assert set(df.columns) <= set(new.columns) and len(new)
        assert new.origin.isin(STATIONS).all() and new.destination.isin(STATIONS).all()
        assert new.type.isin(PRIORITY).all() and new.progress.between(0, 1).all()
        assert new.train.is_unique
        df = new[list(df.columns)].dropna()
    except Exception:
        st.sidebar.error("Use the columns and station names from the CSV in the Trains page.")
df = df[df.origin.map(ZONE).isin(zones)].copy()
if df.empty:
    st.warning("No trains to show. Select at least one zone.")
    st.stop()

# ---------- AI risk engine (transparent rules) ----------
peak = 8 if hour in (7, 8, 9, 17, 18, 19) else 0
night = 6 if hour < 5 else 0
df["predicted_delay"] = (df.delay * 1.1 + WEATHER[weather] * .6 + peak + night).round().astype(int)
df["risk"] = (df.predicted_delay * .9 + df.track_wear * .35 + WEATHER[weather]).clip(0, 100).round().astype(int)
df["level"] = pd.cut(df.risk, [-1, 39, 69, 100], labels=["Low", "Medium", "High"]).astype(str)
start = np.array([STATIONS[x] for x in df.origin])
end = np.array([STATIONS[x] for x in df.destination])
pos = start + (end - start) * df.progress.to_numpy()[:, None]
df["lat"], df["lon"] = pos[:, 0], pos[:, 1]

conflicts = []
for (a, b), g in df.sort_values("progress").groupby(["origin", "destination"]):
    g = g.to_dict("records")
    for back, front in zip(g, g[1:]):
        if front["progress"] - back["progress"] < .08:
            first, second = sorted([back, front], key=lambda t: PRIORITY[t["type"]])
            conflicts.append(dict(section=f"{a} → {b}", first=first["train"], hold=second["train"],
                                  gap=round((front["progress"] - back["progress"]) * 100, 1)))
high = df[df.level == "High"].sort_values("risk", ascending=False)
on_time = (df.predicted_delay <= 15).mean() * 100
health = 100 - df.risk.mean()

def rail_map(data, height=520):
    fig = go.Figure()
    for a, b in ROUTES:
        fig.add_trace(go.Scattermap(lat=[STATIONS[a][0], STATIONS[b][0]], lon=[STATIONS[a][1], STATIONS[b][1]],
                      mode="lines", line=dict(width=2, color="#64748b"), hoverinfo="skip"))
    fig.add_trace(go.Scattermap(lat=[v[0] for v in STATIONS.values()], lon=[v[1] for v in STATIONS.values()],
                  mode="markers", marker=dict(size=9, color="#0d1630"), text=list(STATIONS), hoverinfo="text"))
    for level, color in COLORS.items():
        d = data[data.level == level]
        fig.add_trace(go.Scattermap(lat=d.lat, lon=d.lon, mode="markers", name=level,
                      marker=dict(size=13, color=color), hoverinfo="text",
                      text=d.train + " " + d.type + "<br>Delay " + d.predicted_delay.astype(str) + " min"))
    fig.update_layout(map=dict(style="open-street-map", center=dict(lat=22, lon=80), zoom=3.5),
                      margin=dict(l=0, r=0, t=0, b=0), height=height, showlegend=False)
    st.plotly_chart(fig)

def kpis():
    for col, (name, val) in zip(st.columns(5), [("On time", f"{on_time:.0f}%"),
            ("Average delay", f"{df.predicted_delay.mean():.0f} min"), ("High-risk trains", len(high)),
            ("Section conflicts", len(conflicts)), ("Network health", f"{health:.0f}/100")]):
        col.metric(name, val)

# ---------- Pages ----------
if page == "Home":
    left, right = st.columns([1, 1.1])
    with left:
        st.markdown('<div class="hero">AI-Powered Railway<br><span>Traffic Management</span></div>', unsafe_allow_html=True)
        st.write("Predict delays, spot section conflicts and guide controllers before trains stack up.")
        st.caption("Hackathon prototype running on simulated data.")
    with right:
        rail_map(df, 420)
    kpis()
    st.subheader("How it works")
    for i, (col, step) in enumerate(zip(st.columns(5), ["Collect train and track data", "Apply weather and peak load",
            "Score delay and risk", "Detect section conflicts", "Advise the controller"]), 1):
        col.markdown(f'<div class="card"><h3>{i:02}</h3>{step}</div>', unsafe_allow_html=True)

elif page == "Command center":
    st.header("Command center")
    if len(high):
        st.markdown(f'<div class="alert"><b>{len(high)} high-risk trains.</b> Highest: {high.train.iloc[0]} at {high.risk.iloc[0]}/100.</div>', unsafe_allow_html=True)
    kpis()
    trend = pd.DataFrame({"Hour": range(24), "Delay (min)": [df.delay.mean()*1.1 + WEATHER[weather]*.6
              + (8 if h in (7,8,9,17,18,19) else 6 if h < 5 else 0) for h in range(24)]})
    st.plotly_chart(px.area(trend, x="Hour", y="Delay (min)", title="24-hour delay forecast"))

elif page == "Live map":
    st.header("Live network map")
    pick = st.selectbox("Find a train", ["All trains"] + df.train.tolist())
    rail_map(df if pick == "All trains" else df[df.train == pick], 600)

elif page == "Trains":
    st.header("Train board")
    a, b, c = st.columns(3)
    types = a.multiselect("Type", list(PRIORITY), list(PRIORITY))
    levels = b.multiselect("Risk", list(COLORS), list(COLORS))
    query = c.text_input("Search train number")
    view = df[df.type.isin(types) & df.level.isin(levels) & df.train.str.contains(query, regex=False)]
    st.dataframe(view.drop(columns=["lat", "lon"]), hide_index=True)
    st.download_button("Download CSV", view.to_csv(index=False), "trains.csv")
    t = df.set_index("train").loc[st.selectbox("Train details", df.train)]
    x, y, z = st.columns(3)
    x.metric("Predicted delay", f"{t.predicted_delay} min")
    y.metric("Risk score", f"{t.risk}/100")
    z.metric("Route", f"{t.origin} → {t.destination}")
    st.info(f"Why this score: {t.predicted_delay} min predicted delay, track wear {t.track_wear}/100, {weather.lower()} conditions.")

elif page == "AI control":
    st.header("AI control desk")
    t1, t2, t3 = st.tabs(["Conflicts", "What-if", "Station operations"])
    with t1:
        if not conflicts:
            st.success("No section conflicts right now.")
        for i, c in enumerate(conflicts):
            st.warning(f"{c['section']}: hold {c['hold']} and pass {c['first']} first (gap {c['gap']}% of section).")
            if st.button("Accept advice", key=f"c{i}"):
                record(f"Held {c['hold']} for {c['first']}")
                st.toast("Advice accepted and logged")
    with t2:
        train = st.selectbox("Train", df.train)
        extra = st.slider("Add delay (min)", 0, 120, 20)
        t = df.set_index("train").loc[train]
        hit = df[(df.origin == t.destination) & (df.train != train)]
        st.metric("New predicted delay", f"{t.predicted_delay + extra} min")
        st.write(f"Downstream trains that could be affected: {len(hit) if extra > 10 else 0}")
        limit = {"Low": 110, "Medium": 75, "High": 40}[t.level]
        st.info(f"Speed advisory for {train}: up to {limit} km/h (demo rule).")
    with t3:
        station = st.selectbox("Station", list(STATIONS))
        arr = df[df.destination == station].sort_values("progress", ascending=False).head(12).copy()
        arr["platform"] = [i % 6 + 1 for i in range(len(arr))]
        arr["signal"] = arr.level.map({"Low": "🟢 Proceed", "Medium": "🟡 Caution", "High": "🔴 Stop"})
        st.dataframe(arr[["train", "type", "platform", "signal", "predicted_delay"]], hide_index=True)
        occ = df.groupby(["origin", "destination"]).size().reset_index(name="trains")
        occ["section"] = occ.origin + " → " + occ.destination
        st.plotly_chart(px.bar(occ, x="section", y="trains", title="Track occupancy"))

elif page == "Alerts":
    st.header("Alerts and broadcast")
    for r in high.head(8).itertuples():
        if r.train in ss.ack:
            continue
        severity = "Critical" if r.risk >= 85 else "High"
        st.markdown(f'<div class="alert"><b>{severity}: train {r.train}</b><br>{r.origin} → {r.destination}, risk {r.risk}/100</div>', unsafe_allow_html=True)
        if st.button("Acknowledge", key=f"a{r.train}"):
            ss.ack.add(r.train)
            record(f"Acknowledged alert for {r.train}")
            st.rerun()
    lang = st.radio("Message language", ["English", "Hindi"], horizontal=True)
    train = st.selectbox("Affected train", df.train)
    delay = df.set_index("train").loc[train].predicted_delay
    msg = (f"Train {train} is expected to be {delay} minutes late." if lang == "English"
           else f"ट्रेन {train} के {delay} मिनट देरी से आने की संभावना है।")
    text = st.text_area("Passenger message", msg, key=f"m{lang}{train}{delay}")
    if st.button("Send demo broadcast"):
        record(f"Demo broadcast: {text}")
        st.success("Logged. No real SMS was sent.")
    st.subheader("Activity log")
    st.code("\n".join(ss.log) or "No actions yet.")

elif page == "Infrastructure":
    st.header("Infrastructure health")
    track = df.groupby(["origin", "destination"]).track_wear.mean().reset_index()
    track["section"] = track.origin + " → " + track.destination
    track["health"] = (100 - track.track_wear).round()
    st.plotly_chart(px.bar(track, x="section", y="health", color="health", color_continuous_scale="RdYlGn",
                           range_color=[0, 100], title="Track health"))
    st.subheader("Maintenance priority")
    st.dataframe(track.sort_values("health")[["section", "health"]].head(5), hide_index=True)
    zone_risk = df.assign(zone=df.origin.map(ZONE)).groupby("zone", as_index=False).risk.mean()
    st.plotly_chart(px.bar(zone_risk, x="zone", y="risk", title=f"Risk by zone: {weather}"))
    st.subheader("Level crossings (simulated)")
    near = df[df.progress > .85].head(8)
    st.dataframe(pd.DataFrame({"crossing": "Near " + near.destination, "train": near.train, "gate": "Closed"}), hide_index=True)

else:
    st.header("Reports")
    with st.form("field", clear_on_submit=True):
        place = st.selectbox("Location", list(STATIONS))
        issue = st.selectbox("Issue", ["Track crack", "Signal fault", "Waterlogging", "Obstruction"])
        note = st.text_area("Details")
        if st.form_submit_button("Submit field report"):
            ss.reports.append(dict(time=f"{datetime.now():%H:%M}", place=place, issue=issue, note=note))
            record(f"Field report: {issue} at {place}")
    if ss.reports:
        st.dataframe(pd.DataFrame(ss.reports), hide_index=True)
    summary = (f"RailGuard AI summary ({datetime.now():%d %b %Y}, simulated data)\n"
               f"Trains: {len(df)}\nOn time: {on_time:.0f}%\nHigh risk: {len(high)}\n"
               f"Conflicts: {len(conflicts)}\nField reports: {len(ss.reports)}\n")
    st.download_button("Download summary", summary, "summary.txt")
    with st.expander("All 50 features"):
        features = """Home hero|Home network map|Five headline metrics|Five-stage workflow|Page navigation|Zone filter
Weather simulator|Hour-of-day simulator|New simulation|CSV upload|CSV validation|On-time rate
Average delay|High-risk count|Conflict count|Network health score|High-risk banner|24-hour delay forecast
Route lines|Station markers|Risk-colored trains|Map hover details|Train locator|Train type filter
Risk filter|Train search|Train board|CSV export|Train detail view|Delay prediction
Risk scoring|Score explanation|Conflict detection|Priority-based advice|Accept advice|What-if delay
Downstream impact|Speed advisory|Platform allocation|Signal status|Track occupancy|Alert severity
Alert acknowledgment|English and Hindi messages|Demo broadcast|Activity log|Track health and maintenance priority|Zone weather risk
Level crossing board|Field reports and summary download"""
        for i, f in enumerate(features.replace("\n", "|").split("|"), 1):
            st.write(f"{i}. {f}")
